import {Navigate, useLocation, useRoutes} from "react-router";
import {App} from "./App";
import {modules} from "./navigation";

function WorkbenchPage({page}: {page: string}) {
  const {hash, search} = useLocation();

  if (page === "overview" && hash === "#settings") {
    return <Navigate to={{pathname: "/settings", search}} replace/>;
  }

  return <App page={page}/>;
}

const routes = modules.map(({key, path}) => ({
  path,
  element: <WorkbenchPage page={key}/>,
}));

export function WorkbenchRoutes() {
  return useRoutes([...routes, {path: "*", element: <Navigate to="/" replace/>}]);
}
