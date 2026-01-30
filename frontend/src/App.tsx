import { Navigate, Route, Routes } from "react-router-dom";
import EditorPage from "./pages/EditorPage";
import UploadPage from "./pages/UploadPage";

const App = () => {
  return (
    <Routes>
      <Route path="/" element={<UploadPage />} />
      <Route path="/editor" element={<EditorPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export default App;
