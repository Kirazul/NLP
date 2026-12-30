import "@fontsource-variable/figtree";
import "@fontsource/jetbrains-mono/latin-400.css";
import "@fontsource/jetbrains-mono/latin-700.css";
import "./app.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router";

import { Analyze } from "./pages/Analyze";
import { Complaints } from "./pages/Complaints";
import { Evaluation } from "./pages/Evaluation";
import { Overview } from "./pages/Overview";
import { Problems } from "./pages/Problems";
import { ProblemView } from "./pages/ProblemView";
import { Shell } from "./parts/Shell";

const router = createBrowserRouter([
  {
    element: <Shell />,
    children: [
      { path: "/", element: <Overview /> },
      { path: "/analyze", element: <Analyze /> },
      { path: "/problems", element: <Problems /> },
      { path: "/complaints", element: <Complaints /> },
      { path: "/problems/:id", element: <ProblemView /> },
      { path: "/evaluation", element: <Evaluation /> },
      { path: "*", element: <Overview /> },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode><RouterProvider router={router} /></StrictMode>,
);
