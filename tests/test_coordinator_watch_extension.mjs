// Loads pi/extensions/coordinator-watch.ts against a fake pi API, with a fake fleet_watch.py and hc, to check how
// watcher lines reach the session. Skipped when pi's install (for jiti and the extension's imports) is not found.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createServer } from "node:net";
import { chmodSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
let piDir;
try {
	piDir = join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "@earendil-works", "pi-coding-agent");
} catch {}
const usable = piDir && existsSync(join(piDir, "node_modules", "jiti"));

function sandbox(watcherLines, hcStates) {
	const dir = mkdtempSync(join(tmpdir(), "cw-"));
	const scripts = join(dir, "scripts");
	execFileSync("mkdir", ["-p", scripts, join(dir, "bin")]);
	// First run prints the lines and exits; later runs wait to be stopped, as a watcher with nothing to say does.
	writeFileSync(join(scripts, "fleet_watch.py"), `import os, sys, time
mark = os.path.join(${JSON.stringify(dir)}, "ran")
if not os.path.exists(mark):
    open(mark, "w").close()
    print(${JSON.stringify(watcherLines.join("\n"))})
    sys.exit(0)
time.sleep(600)
`);
	const cases = Object.entries(hcStates).map(([name, state]) =>
		`  ${name}) echo '{"address":"${name}","status":{"state":"${state}"}}' ;;`).join("\n");
	writeFileSync(join(dir, "bin", "hc"), `#!/bin/sh\n[ "$1" = get ] || exit 0\ncase "$2" in\n${cases}\n  *) exit 3 ;;\nesac\n`);
	chmodSync(join(dir, "bin", "hc"), 0o755);
	process.env.COORDINATOR_SCRIPTS = scripts;
	process.env.PATH = `${join(dir, "bin")}:${process.env.PATH}`;
	delete process.env.HC_TERMINAL_ID;
}

async function load() {
	// The same aliases pi's own extension loader gives an extension.
	const loader = join(piDir, "dist", "core", "extensions", "loader.js");
	const require = createRequire(loader);
	const { createJiti } = require("jiti");
	const jiti = createJiti(import.meta.url, {
		moduleCache: false,
		alias: {
			"@earendil-works/pi-ai": join(piDir, "dist", "core", "extensions", "pi-ai-extension-view.js"),
			"@earendil-works/pi-coding-agent": join(piDir, "dist", "index.js"),
			typebox: require.resolve("typebox"),
		},
	});
	const mod = await jiti.import(join(root, "pi", "extensions", "coordinator-watch.ts"));
	const handlers = {};
	const sent = [];
	let tool;
	let active = ["read", "bash", "todo", "coordinator_watch"];
	const pi = {
		getActiveTools: () => [...active],
		setActiveTools: (names) => (active = [...names]),
		on: (name, fn) => (handlers[name] = fn),
		registerTool: (t) => (tool = t),
		registerCommand: () => {},
		sendMessage: (message) => sent.push(message.content),
		appendEntry: () => {},
	};
	(mod.default ?? mod)(pi);
	const ctx = { hasUI: false, ui: { setStatus() {}, notify() {} } };
	return { handlers, sent, tool, ctx, active: () => active };
}

const until = async (check, ms = 5000) => {
	const end = Date.now() + ms;
	while (!check()) {
		if (Date.now() > end) throw new Error("timed out");
		await new Promise((r) => setTimeout(r, 50));
	}
};

test("only the parent labels its Herdr session", { skip: !usable }, async t => {
	const previous = { ...process.env };
	sandbox([], {});
	const dir = dirname(process.env.COORDINATOR_SCRIPTS);
	const socket = join(dir, 'core.sock');
	const server = createServer();
	t.after(() => {
		server.close();
		for (const key of Object.keys(process.env)) if (!(key in previous)) delete process.env[key];
		Object.assign(process.env, previous);
		rmSync(dir, { recursive: true, force: true });
	});
	await new Promise((resolve, reject) => server.once('error', reject).listen(socket, resolve));
	writeFileSync(join(dir, 'bin', 'hc'), `#!/bin/sh\nif [ "$1" = label ]; then echo "$3" >> '${dir}/labels'; fi\n`);
	Object.assign(process.env, { HC_TERMINAL_ID: 't1', HC_TERMINAL_SOCKET: socket });
	const { handlers, ctx } = await load();
	for (const [id, child, runner] of [['main','',''],['child','1',''],['runner','','123'],['both','1','123']]) {
		Object.assign(process.env, { PI_SUBAGENT_CHILD: child, PI_SUBAGENT_RUNNER_PID: runner });
		ctx.sessionManager = { getSessionId: () => id, getBranch: () => [] };
		await handlers.session_start({ reason: 'startup' }, ctx);
	}
	assert.equal(readFileSync(join(dir, 'labels'), 'utf8'), 'pi.session=main\n');
});

test("lines that arrive mid-turn wait for the turn to settle, and stale ones are dropped", { skip: !usable }, async () => {
	sandbox(["settled early error", "settled middle done", "report middle /tmp/REPORT.md"],
		{ early: "working", middle: "done" });
	const { handlers, sent, tool, ctx } = await load();
	await handlers.agent_start({}, ctx);
	const armed = await tool.execute("1", { action: "arm", domain: "demo" }, undefined, undefined, ctx);
	assert.match(armed.content[0].text, /^armed/);
	await new Promise((r) => setTimeout(r, 1500));
	assert.equal(sent.length, 0, "nothing is sent while the turn runs");
	await handlers.agent_settled({}, ctx);
	await until(() => sent.length === 1);
	assert.match(sent[0], /While you were busy/);
	assert.match(sent[0], /settled middle done\nreport middle \/tmp\/REPORT.md/);
	assert.doesNotMatch(sent[0], /settled early/);
	assert.match(sent[0], /next: skip any line .* as settled\.md says/);
	await handlers.session_shutdown({}, ctx);
});

test("lines that arrive while the session is idle wake it at once", { skip: !usable }, async () => {
	sandbox(["settled solo done"], { solo: "done" });
	const { handlers, sent, tool, ctx } = await load();
	await tool.execute("1", { action: "arm", domain: "demo" }, undefined, undefined, ctx);
	await until(() => sent.length === 1);
	assert.match(sent[0], /^fleet_watch.py woke you:\nsettled solo done/);
	assert.match(sent[0], /follow-up on a delegate's result to that delegate/);
	assert.match(sent[0], /end a delegate this turn once nothing from it waits on the user/);
	await handlers.session_shutdown({}, ctx);
});

test("a wake with no settled delegate carries no hint about ending one", { skip: !usable }, async () => {
	sandbox(["slot free demo"], {});
	const { handlers, sent, tool, ctx } = await load();
	await tool.execute("1", { action: "arm", domain: "demo" }, undefined, undefined, ctx);
	await until(() => sent.length === 1);
	assert.match(sent[0], /watch-events\.md says\. The watcher/);
	assert.doesNotMatch(sent[0], /end a delegate/);
	await handlers.session_shutdown({}, ctx);
});

test("a coordinator session runs without the todo tool; other sessions keep it", { skip: !usable }, async () => {
	sandbox([], {});
	const plain = await load();
	await plain.handlers.before_agent_start({ messageType: "user", prompt: "fix the build" }, plain.ctx);
	assert.ok(plain.active().includes("todo"));

	const coordinator = await load();
	const prompt = '<skill name="coordinator" location="/x/SKILL.md">\n# Coordinator\n</skill>\n\ndida';
	await coordinator.handlers.before_agent_start({ messageType: "user", prompt }, coordinator.ctx);
	assert.deepEqual(coordinator.active(), ["read", "bash", "coordinator_watch"]);
});
