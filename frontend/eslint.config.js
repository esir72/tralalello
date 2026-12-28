import js from "@eslint/js";
import hooks from "eslint-plugin-react-hooks";
import ts from "typescript-eslint";

export default [
  { ignores: ["dist/", "dist-vercel/", ".vercel/"] },
  js.configs.recommended,
  ...ts.configs.recommended,
  { files: ["**/*.tsx"], ...hooks.configs.flat.recommended },
];
