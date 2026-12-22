import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";

const config = [
  { ignores: [".next/**", "test-results/**", "next-env.d.ts"] },
  ...next,
  ...typescript,
  // Off on purpose: every hit is data loading or reading browser-only state (URL, localStorage) after
  // hydration, which cannot be done during render. Revisit if a data-fetching library is adopted.
  { rules: { "react-hooks/set-state-in-effect": "off" } },
  { files: ["postcss.config.mjs"], rules: { "import/no-anonymous-default-export": "off" } },
];

export default config;
