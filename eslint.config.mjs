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
    "TextEncoder",
    "localStorage",
    "sessionStorage",
    "crypto",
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
  {
    // Worker backend modules (ES modules, Workers runtime globals).
    files: ["worker/src/*.js", "usage.js"],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: {
        crypto: "readonly",
        Request: "readonly",
        Response: "readonly",
        URL: "readonly",
        btoa: "readonly",
        TextEncoder: "readonly",
        console: "readonly",
      },
    },
    rules: {
      "no-undef": "error",
      "no-unused-vars": "error",
      "no-redeclare": "error",
      "no-unreachable": "error",
      eqeqeq: "error",
    },
  },
];
