// S1: a link (?mcp=) may only connect to a relay on this computer; the add-on may still use wss://. Plain node, no browser.
import { mcpConfig, mcpValidate } from "../demo/src/mcp.js";
const q = (mcp, t = "x") => mcpConfig(new URLSearchParams({ mcp, mcptoken: t }));
console.warn = () => {};
const rows = [
  ["localhost link", !!q("ws://127.0.0.1:8123"), true], ["localhost name link", !!q("ws://localhost:8123/x"), true],
  ["remote wss link", !!q("wss://evil.example/x"), false], ["remote ws link", !!q("ws://evil.example"), false],
  ["userinfo trick", !!q("ws://localhost:1@evil.example/"), false], ["lookalike host", !!q("wss://localhost.evil.example/"), false],
  ["wss localhost link", !!q("wss://localhost:1/"), false], ["no token", !!q("ws://localhost:1", ""), false],
  ["add-on wss", !mcpValidate("wss://relay.example/", "x").error, true],
];
let bad = 0;
for (const [n, got, want] of rows) { if (got !== want) bad++; console.log(got === want ? "PASS" : "FAIL", n); }
console.log(bad ? "FAIL s1_mcp_link" : "PASS s1_mcp_link"); process.exit(bad ? 1 : 0);
