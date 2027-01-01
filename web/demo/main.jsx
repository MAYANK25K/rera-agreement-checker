// Starts the demo page: puts Demo into the empty box of index.html.
//
// Vite begins here when it builds the page. The style is the one of the real page.
import { createRoot } from "react-dom/client";
import "../src/style.css";
import { Demo } from "./Demo.jsx";

createRoot(document.getElementById("root")).render(<Demo />);
