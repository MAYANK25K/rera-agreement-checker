// Talks to worker.js: get it ready, check one PDF, or stop.
//
// main.js uses it. A worker that broke or was stopped is thrown away, and the next file gets a
// new one.
let worker = null;
let fail = null;

export function stop() {
  worker?.terminate();
  worker = null;
}

function broken() {
  stop();
  fail?.(new Error("The checker stopped."));
}

// Called when the visitor reaches for the button, so the download starts while they choose.
export function prepare() {
  if (worker) return;
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.onerror = broken;
}

export function check(bytes, tell) {
  prepare();
  return new Promise((done, failed) => {
    fail = failed;
    worker.onmessage = ({ data }) => {
      if (data.broken) broken();
      else if (data.found) done(data.found);
      else tell(data.page, data.pages);
    };
    worker.postMessage(bytes);
  });
}
