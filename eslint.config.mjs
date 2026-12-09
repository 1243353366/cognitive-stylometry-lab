// ESLint flat config for script.js (browser script, no modules).
// Self-contained on purpose: this repo has no Node project, so the
// config cannot import @eslint/js or globals from node_modules when
// ESLint runs from the pre-commit hook environment. It enables the
// core correctness rules that matter for one small script, and lists
// common window properties as globals so that shadowing one (the
// original `const status` bug) fails no-redeclare.
const browserGlobals = Object.fromEntries(
  [
    "document",
    "window",
    "console",
    "setTimeout",
    "clearTimeout",
    "setInterval",
    "clearInterval",
    "fetch",
    "localStorage",
    "sessionStorage",
    "navigator",
    "location",
    "history",
    "screen",
    "status",
    "name",
    "event",
    "top",
    "parent",
    "frames",
    "length",
    "closed",
    "opener",
    "innerWidth",
    "innerHeight",
  ].map((name) => [name, "readonly"]),
);

export default [
  {
    files: ["script.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "script",
      globals: browserGlobals,
    },
    rules: {
      "no-undef": "error",
      "no-unused-vars": "error",
      "no-redeclare": "error",
      "no-unreachable": "error",
      "no-dupe-keys": "error",
      "no-dupe-args": "error",
      "no-constant-condition": "error",
      "use-isnan": "error",
      "valid-typeof": "error",
      eqeqeq: "error",
    },
  },
];
