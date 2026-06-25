import { Routes, Route } from "react-router-dom";
import MainLayout from "./pages/MainLayout";
import LiteratureList from "./pages/LiteratureList";
import LiteratureDetail from "./pages/LiteratureDetail";

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<LiteratureList />} />
        <Route path="/literature/:id" element={<LiteratureDetail />} />
      </Route>
    </Routes>
  );
}
