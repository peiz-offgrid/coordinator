// Every skill's frontmatter must parse with the YAML parser pi uses, or pi skips the skill with a warning.
// Skipped when pi's install is not found.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
let piDir;
try {
	piDir = join(execFileSync("npm", ["root", "-g"], { encoding: "utf8" }).trim(), "@earendil-works", "pi-coding-agent");
} catch {}
const usable = piDir && existsSync(join(piDir, "node_modules", "yaml"));

test("each skill's frontmatter parses, with a name and a description pi accepts", { skip: !usable }, () => {
	const { parse } = createRequire(join(piDir, "package.json"))("yaml");
	for (const skill of readdirSync(join(root, "skills"))) {
		const text = readFileSync(join(root, "skills", skill, "SKILL.md"), "utf8");
		const match = text.match(/^---\n([\s\S]*?)\n---\n/);
		assert.ok(match, `${skill}: no frontmatter`);
		const front = parse(match[1]);
		assert.equal(front.name, skill);
		assert.ok(typeof front.description === "string" && front.description.length <= 1024, `${skill}: description`);
	}
});
