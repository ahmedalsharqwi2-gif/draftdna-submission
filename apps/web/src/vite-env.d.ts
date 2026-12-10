/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
  readonly VITE_API_BASE?: string;
  readonly VITE_GRID_DEMO?: string;
  readonly VITE_REAL_DEMO?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
