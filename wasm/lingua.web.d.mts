export * from "./lingua.mjs";
/** Fetches the module and the models. Await it before using the classes. */
export default function init(options?: { wasm?: string | URL; models?: string | URL }): Promise<void>;
