// Starts the page: puts App into the empty box of index.html.
//
// Vite begins here when it builds the page.
import { createRoot } from "react-dom/client";
import { App } from "./App.jsx";
import "./style.css";

createRoot(document.getElementById("root")).render(<App />);
