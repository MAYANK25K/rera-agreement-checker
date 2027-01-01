// Draws the pages of the chosen PDF, in the browser.
//
// App.jsx calls openPdf() and web/demo/desk.js calls draw(). The server keeps no file, so it cannot
// draw a page later. pdf.js reads the file that the user chose, and nothing is sent again.
import { GlobalWorkerOptions, getDocument } from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";

GlobalWorkerOptions.workerSrc = worker;
let opened = null;

export async function openPdf(file) {
  opened?.destroy();
  opened = getDocument({ data: await file.arrayBuffer() });
  opened.promise.catch(() => {}); // draw() meets the same error, and then the page stays empty
}

export async function draw(number, across) {
  const page = await (await opened.promise).getPage(number);
  const viewport = page.getViewport({ scale: across / page.getViewport({ scale: 1 }).width });
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(viewport.width);
  canvas.height = Math.round(viewport.height);
  await page.render({ canvas, viewport }).promise;
  const { width, height, data } = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height);
  return { width, height, pixels: data };
}
