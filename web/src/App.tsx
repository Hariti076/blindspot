import { BrowserRouter } from "react-router";
import { DataProvider } from "./data";
import { AuthProvider } from "./auth";
import { Shell } from "./shell/Shell";

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <DataProvider>
          <Shell />
        </DataProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
