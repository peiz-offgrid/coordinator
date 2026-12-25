// coordinator-watch: runs a coordinator's fleet watcher (fleet_watch.py) inside its pi session and turns each
// exit's lines into a follow-up message that wakes the session. It also keeps the terminal's pi.session label
// current, so the fleet scripts can find any pi session's file, and hands the session a short fleet status after
// each compaction.
//
// Install: link this file into ~/.pi/agent/extensions/ (install.sh does). The scripts are found at
// $COORDINATOR_SCRIPTS, else <pi agent dir>/skills/coordinator/scripts, else ~/.agents/skills/coordinator/scripts.

import { type ChildProcess, execFile, spawn } from "node:child_process";
import { existsSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { StringEnum } from "@earendil-works/pi-ai";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const ENTRY = "coordinator-watch";
const MESSAGE = "coordinator-watch";
// Lines that end the watch for good: arming again would only repeat them. "stopped" also comes from our own
// SIGTERM, which says nothing to the session.
const FINAL = /^(stopped|owner gone|no agent |no notes |old state |locked |no fleet )/;
// Lines after which the watch should simply run again, after a pause.
const RETRY = /^(blind |parent gone)/;
const RETRY_DELAY_MS = 60_000;
// Tools a coordinator session runs without: its notes are its tracker, and each extra tool call costs a turn.
// COORDINATOR_HIDDEN_TOOLS replaces the list, comma-separated; empty keeps every tool.
const HIDDEN_TOOLS = (process.env.COORDINATOR_HIDDEN_TOOLS ?? "todo").split(",").map((name) => name.trim())
	.filter(Boolean);
const COORDINATOR_PROMPT = /^\s*(?:\/skill:coordinator\b|<skill name="coordinator"[\s>])/;
const FAST_FAILURE_MS = 10_000;
const MAX_FAST_FAILURES = 3;

type WatchArgs = { domain?: string; agents?: string[]; prs?: string[] };
type Saved = { armed: boolean; args?: WatchArgs };

function agentDir(): string {
	return process.env.PI_CODING_AGENT_DIR || join(homedir(), ".pi", "agent");
}

function scriptsDir(): string | undefined {
	const candidates = [
		process.env.COORDINATOR_SCRIPTS,
		join(agentDir(), "skills", "coordinator", "scripts"),
		join(homedir(), ".agents", "skills", "coordinator", "scripts"),
	];
	return candidates.find((dir) => dir && existsSync(join(dir, "fleet_watch.py")));
}

function inHerdr(): boolean {
	const socket = process.env.HC_TERMINAL_SOCKET;
	return Boolean(process.env.HC_TERMINAL_ID && socket && statSync(socket, { throwIfNoEntry: false })?.isSocket());
}

function hc(args: string[]): Promise<string> {
	return new Promise((resolve) => {
		execFile("hc", args, { timeout: 10_000, env: { ...process.env, HC_SOCKET: process.env.HC_TERMINAL_SOCKET } },
			(error, stdout) => resolve(error ? "" : stdout));
	});
}

function argv(args: WatchArgs): string[] {
	return [
		...(args.domain ? ["--domain", args.domain] : []),
		...(args.agents ?? []).flatMap((name) => ["--agent", name]),
		...(args.prs ?? []).flatMap((spec) => ["--pr", spec]),
	];
}

// The coordinator skill's file for each kind of line, so a wake names only what it needs read.
function guideFor(lines: string[]): string {
	const files = new Set<string>();
	for (const line of lines) {
		const kind = line.split(" ")[0];
		if (kind === "settled" || kind === "report") files.add("settled.md");
		else if (["slot", "due", "issue", "pr", "main"].includes(kind)) files.add("watch-events.md");
		else files.add("watch.md");
	}
	return [...files].join(" and ");
}

// What a settled delegate most often needs besides its guide: the follow-up goes to it, and a finished one is ended.
function settledHint(lines: string[]): string {
	const settled = lines.some((line) => ["settled", "report"].includes(line.split(" ")[0]));
	return settled
		? " Send a follow-up on a delegate's result to that delegate, not a new one; end a delegate this turn once nothing from it waits on the user."
		: "";
}

function describe(args: WatchArgs): string {
	return argv(args).join(" ") || "(this terminal's domain)";
}

export default function (pi: ExtensionAPI) {
	let child: ChildProcess | undefined;
	let current: WatchArgs | undefined;
	// Watchers this extension stopped: their "stopped" line says nothing to the session.
	const stoppedByUs = new WeakSet<ChildProcess>();
	let retryTimer: NodeJS.Timeout | undefined;
	let fastFailures = 0;
	let sessionId = "";
	let ctxRef: ExtensionContext | undefined;
	// While the session runs a turn, event lines wait here. Delivered as soon as they arrive, they would queue behind
	// the turn anyway, and by then the turn may have handled them: they are checked again when the session settles.
	let busy = false;
	// This session runs the coordinator skill: from its prompt, or its terminal's labels when resumed.
	let coordinatorSession = false;

	function hideTools() {
		if (!coordinatorSession || !HIDDEN_TOOLS.length) return;
		const active = pi.getActiveTools();
		const kept = active.filter((name) => !HIDDEN_TOOLS.includes(name));
		if (kept.length !== active.length) pi.setActiveTools(kept);
	}
	const held: string[] = [];

	function setStatus(text: string | undefined) {
		if (ctxRef?.hasUI) ctxRef.ui.setStatus(ENTRY, text);
	}

	function wake(text: string) {
		pi.sendMessage({ customType: MESSAGE, content: text, display: true }, { triggerTurn: true, deliverAs: "followUp" });
	}

	function wakeWithEvents(lines: string[]) {
		if (!busy) {
			wake(`fleet_watch.py woke you:\n${lines.join("\n")}\n` +
				`next: handle each line as ${guideFor(lines)} says.${settledHint(lines)} The watcher is already armed again: do not arm it.`);
			return;
		}
		for (const line of lines) if (!held.includes(line)) held.push(line);
	}

	// A "settled <name> <state>" line is stale when the delegate is gone or shows another state now, as when it was
	// ended and started again during the turn; its "report <name>" line goes with it.
	async function stillTrue(lines: string[]): Promise<string[]> {
		const stale = new Set<string>();
		for (const line of lines) {
			const [kind, name, state] = line.split(" ");
			if (kind !== "settled" || !name) continue;
			try {
				const terminal = JSON.parse(await hc(["get", name, "--json"]) || "null");
				const status = terminal?.status;
				const now = typeof status === "string" ? status : status?.state;
				if (!terminal || (now && state && now !== state)) stale.add(name);
			} catch {
				stale.add(name);
			}
		}
		return lines.filter((line) => {
			const [kind, name] = line.split(" ");
			return !((kind === "settled" || kind === "report") && stale.has(name));
		});
	}

	async function deliverHeld() {
		if (!held.length) return;
		const lines = await stillTrue(held.splice(0));
		if (!lines.length || busy) {
			if (busy) held.push(...lines);
			return;
		}
		wake(`While you were busy, fleet_watch.py saw:\n${lines.join("\n")}\n` +
			`next: skip any line your last turn already handled, and handle the rest as ${guideFor(lines)} says.${settledHint(lines)} ` +
			"The watcher is already armed again: do not arm it.");
	}

	function stop(): Promise<void> {
		if (retryTimer) clearTimeout(retryTimer);
		retryTimer = undefined;
		const running = child;
		child = undefined;
		if (!running || running.exitCode !== null) return Promise.resolve();
		stoppedByUs.add(running);
		return new Promise((resolve) => {
			const timer = setTimeout(() => {
				running.kill("SIGKILL");
				resolve();
			}, 30_000);
			running.once("exit", () => {
				clearTimeout(timer);
				resolve();
			});
			running.kill("SIGTERM");
		});
	}

	function start(args: WatchArgs): string {
		const scripts = scriptsDir();
		if (!scripts) return "coordinator-watch: fleet_watch.py not found; set COORDINATOR_SCRIPTS or run install.sh";
		current = args;
		const startedAt = Date.now();
		const proc = spawn("python3", [join(scripts, "fleet_watch.py"), ...argv(args)], {
			env: { ...process.env, COORDINATOR_WATCH_EXTENSION: "1", COORDINATOR_OWNER_SESSION: sessionId },
			stdio: ["ignore", "pipe", "pipe"],
		});
		child = proc;
		let out = "";
		let err = "";
		proc.stdout?.on("data", (chunk) => (out += chunk));
		proc.stderr?.on("data", (chunk) => (err += chunk));
		proc.on("error", (error) => (err += String(error)));
		proc.on("close", (code) => {
			if (child === proc) child = undefined;
			if (stoppedByUs.has(proc)) return;
			const lines = out.split("\n").map((line) => line.trimEnd()).filter((line) => line && line !== "alive");
			const final = lines.some((line) => FINAL.test(line)) || code === 2;
			const retry = lines.some((line) => RETRY.test(line));
			const events = lines.filter((line) => !FINAL.test(line) && !RETRY.test(line));
			if (!lines.length && code !== 0) {
				fastFailures = Date.now() - startedAt < FAST_FAILURE_MS ? fastFailures + 1 : 0;
				if (fastFailures >= MAX_FAST_FAILURES) {
					setStatus("watch: failed");
					wake(`coordinator-watch: fleet_watch.py ${describe(args)} failed ${fastFailures} times in a row ` +
						`(exit ${code}). Nothing is watching the fleet.\n${err.trim().slice(-1500)}\n` +
						"Fix the cause, then arm it again with the coordinator_watch tool.");
					return;
				}
				retryTimer = setTimeout(() => start(args), RETRY_DELAY_MS);
				return;
			}
			fastFailures = 0;
			if (final) {
				setStatus("watch: off");
				pi.appendEntry(ENTRY, { armed: false, args });
				wake(`fleet_watch.py ${describe(args)} ended (exit ${code}):\n${lines.join("\n")}\n` +
					(err.trim() ? `stderr: ${err.trim().slice(-800)}\n` : "") +
					"Nothing is watching the fleet.\nnext: handle each line as watch.md says, then arm it again with " +
					"the coordinator_watch tool.");
				return;
			}
			if (events.length) wakeWithEvents(events);
			if (retry) {
				retryTimer = setTimeout(() => start(args), RETRY_DELAY_MS);
			} else {
				start(args);
			}
		});
		setStatus(`watch: ${args.domain ?? "on"}`);
		return `armed: fleet_watch.py ${describe(args)} (pid ${proc.pid})`;
	}

	async function labelSession() {
		// Detached runners inherit the parent's terminal, but do not own its session label.
		if (process.env.PI_SUBAGENT_CHILD || process.env.PI_SUBAGENT_RUNNER_PID || !inHerdr() || !sessionId) return;
		await hc(["label", process.env.HC_TERMINAL_ID as string, `pi.session=${sessionId}`]);
	}

	async function coordinatorDomain(): Promise<string | undefined> {
		if (!inHerdr()) return undefined;
		try {
			const terminal = JSON.parse(await hc(["get", process.env.HC_TERMINAL_ID as string, "--json"]));
			const labels = terminal?.labels ?? {};
			return labels["fleet.role"] === "coordinator" ? labels["fleet.domain"] : undefined;
		} catch {
			return undefined;
		}
	}

	pi.on("session_start", async (event, ctx) => {
		ctxRef = ctx;
		sessionId = ctx.sessionManager.getSessionId() ?? "";
		await labelSession();
		const claimedDomain = await coordinatorDomain();
		if (claimedDomain) coordinatorSession = true;
		// Arm again after /reload, or when this session is resumed, if it was armed when it stopped.
		if (event.reason === "new" || event.reason === "fork") return;
		const saved = ctx.sessionManager.getBranch().filter((entry) => entry.type === "custom" && entry.customType === ENTRY)
			.map((entry) => (entry as { data?: Saved }).data).pop();
		if (!saved?.armed || !saved.args) return;
		if (saved.args.domain && claimedDomain !== saved.args.domain) return;
		const result = start(saved.args);
		ctx.ui.notify(`coordinator-watch: ${result}`, "info");
	});

	pi.on("before_agent_start", async (event) => {
		if (!coordinatorSession && event.messageType === "user" && COORDINATOR_PROMPT.test(event.prompt ?? "")) {
			coordinatorSession = true;
		}
		hideTools();
	});

	pi.on("agent_start", async () => {
		busy = true;
	});

	pi.on("agent_settled", async () => {
		busy = false;
		await deliverHeld();
	});

	pi.on("session_shutdown", async () => {
		await stop();
	});

	pi.on("session_compact", async () => {
		const domain = current?.domain ?? (await coordinatorDomain());
		const scripts = scriptsDir();
		if (!domain || !scripts) return;
		execFile("python3", [join(scripts, "fleet_status.py"), "--after-compaction", domain], { timeout: 30_000 },
			(error, stdout) => {
				const text = stdout.trim();
				if (!text) return;
				pi.sendMessage({
					customType: MESSAGE,
					content: `After compaction, from fleet_status.py --after-compaction ${domain}:\n${text}\n` +
						`Run fleet_status.py --resume ${domain} for the notes and pull requests before acting on an item.`,
					display: true,
				}, { deliverAs: "steer" });
				void error;
			});
	});

	pi.registerTool({
		name: "coordinator_watch",
		label: "Coordinator watch",
		description:
			"Arm, disarm or check the coordinator's fleet watcher (fleet_watch.py). Armed, it runs in the background " +
			"and each time something in the fleet needs the coordinator, its lines arrive as a follow-up message, " +
			"after which it arms itself again.",
		promptSnippet: "Arm, disarm or check the coordinator's fleet watcher",
		promptGuidelines: [
			"Use coordinator_watch to arm the fleet watcher, never fleet_watch.py from bash: a watcher started from bash cannot wake the session.",
		],
		parameters: Type.Object({
			action: StringEnum(["arm", "disarm", "status"] as const),
			domain: Type.Optional(Type.String({ description: "the coordinator's domain, as for fleet_watch.py --domain" })),
			agents: Type.Optional(Type.Array(Type.String(), { description: "extra --agent names" })),
			prs: Type.Optional(Type.Array(Type.String(), { description: "extra --pr specs, as <repo path>#<number>" })),
		}),
		async execute(_id, params, _signal, _onUpdate, ctx) {
			ctxRef = ctx;
			let text: string;
			if (params.action === "status") {
				text = child && child.exitCode === null
					? `armed: fleet_watch.py ${describe(current ?? {})} (pid ${child.pid})`
					: retryTimer ? `waiting to arm again: fleet_watch.py ${describe(current ?? {})}` : "not armed";
			} else if (params.action === "disarm") {
				await stop();
				pi.appendEntry(ENTRY, { armed: false, args: current });
				setStatus(undefined);
				text = "disarmed";
			} else {
				coordinatorSession = true;
				hideTools();
				const args: WatchArgs = { domain: params.domain, agents: params.agents, prs: params.prs };
				if (!args.domain && !args.agents?.length && !args.prs?.length) args.domain = await coordinatorDomain();
				await stop();
				fastFailures = 0;
				text = start(args);
				if (text.startsWith("armed")) pi.appendEntry(ENTRY, { armed: true, args });
			}
			return { content: [{ type: "text", text }], details: { text } };
		},
	});

	pi.registerCommand("coordinator-watch", {
		description: "Show whether this session's fleet watcher runs",
		handler: async (_args, ctx) => {
			const text = child && child.exitCode === null
				? `armed: fleet_watch.py ${describe(current ?? {})} (pid ${child.pid})` : "not armed";
			ctx.ui.notify(text, "info");
		},
	});
}
