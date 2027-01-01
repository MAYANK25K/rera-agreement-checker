// Starts the page: puts App into the empty box of index.html.
//
// Vite begins here when it builds the page. The first five styles are the ones of the online page.
import { createRoot } from "react-dom/client";
import "../demo/base.css";
import "../demo/home.css";
import "../demo/list.css";
import "../demo/desk.css";
import "../demo/pages.css";
import "./style.css";
import { App } from "./App.jsx";

createRoot(document.getElementById("root")).render(<App />);
