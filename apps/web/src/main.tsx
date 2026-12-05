import {createRoot} from "react-dom/client";
import {BrowserRouter} from "react-router";
import {WorkbenchRoutes} from "./app/WorkbenchRoutes";
import "./i18n";
import "./styles/theme.css";
import "./styles/global.css";

createRoot(document.getElementById("root")!).render(<BrowserRouter><WorkbenchRoutes/></BrowserRouter>);
