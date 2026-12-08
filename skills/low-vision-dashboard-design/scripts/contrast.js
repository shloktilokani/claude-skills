#!/usr/bin/env node
// WCAG 2.x contrast-ratio checker for the low-vision-dashboard-design skill (see ../SKILL.md).
// Zero dependencies. Reads #rgb or #rrggbb colours (resolve tokens to hex first).
//
// Usage:
//   node contrast.js "#1a1a1a" "#ffffff"          one pair against the default 4.5:1
//   node contrast.js "#1a1a1a" "#ffffff" 7        one pair against a custom minimum
//   node contrast.js --pairs pairs.json           many pairs, e.g.
//     [{ "fg": "#1a1a1a", "bg": "#ffffff", "min": 7, "what": "card outline, light" },
//      { "fg": "#f2f2f2", "bg": "#121212", "min": 7, "what": "card outline, dark" }]
//
// Common minimums: 4.5 body text (WCAG AA), 3 large text and UI boundaries (AA, non-text),
// 7 text and outlines when designing for low vision (AAA).
//
// Exit codes: 0 all pass, 1 any pair below its minimum, 2 bad input. Use it as a CI or pre-commit gate.

'use strict';

const DEFAULT_MIN = 4.5;

function channel(c) {
	const v = c / 255;
	return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
}

function luminance(hex) {
	let h = String(hex).trim().replace(/^#/, '');
	if (h.length === 3) h = h.split('').map((x) => x + x).join('');
	if (!/^[0-9a-f]{6}$/i.test(h)) {
		throw new Error(`not a #rgb or #rrggbb colour: ${hex} (composite any transparency first)`);
	}
	const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
	return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function contrast(a, b) {
	const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
	return (hi + 0.05) / (lo + 0.05);
}

function check({ fg, bg, min = DEFAULT_MIN, what = '' }) {
	const ratio = contrast(fg, bg);
	const ok = ratio >= min;
	const label = what ? `  ${what}` : '';
	console.log(`${ok ? 'PASS' : 'FAIL'}  ${fg} on ${bg} = ${ratio.toFixed(2)}:1 (min ${min}:1)${label}`);
	return ok;
}

function main(args) {
	let pairs;
	if (args[0] === '--pairs' && args[1]) {
		pairs = JSON.parse(require('fs').readFileSync(args[1], 'utf8'));
		if (!Array.isArray(pairs) || pairs.length === 0) throw new Error('pairs file must contain a non-empty JSON array');
		for (const p of pairs) if (p.min !== undefined && (!Number.isFinite(p.min) || p.min < 1)) throw new Error(`bad min in pair: ${JSON.stringify(p)}`);
	} else if (args.length >= 2 && args[0] !== '--pairs') {
		const min = args[2] === undefined ? DEFAULT_MIN : Number(args[2]);
		if (!Number.isFinite(min) || min < 1) throw new Error(`minimum must be a number >= 1: ${args[2]}`);
		pairs = [{ fg: args[0], bg: args[1], min }];
	} else {
		console.error('usage: node contrast.js <fg> <bg> [min] | --pairs pairs.json');
		return 2;
	}
	const results = pairs.map(check);
	return results.every(Boolean) ? 0 : 1;
}

if (require.main === module) {
	try {
		process.exit(main(process.argv.slice(2)));
	} catch (err) {
		console.error(`error: ${err.message}`);
		process.exit(2);
	}
}

module.exports = { contrast, luminance, check };
