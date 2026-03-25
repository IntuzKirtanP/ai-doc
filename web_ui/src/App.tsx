import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import Connect from './pages/Connect';
import Docs from './pages/Docs';
import Pending from './pages/Pending';
import './App.css';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/connect" element={<Connect />} />
        <Route path="/docs/:connectionId" element={<Docs />} />
        <Route path="/pending/:connectionId" element={<Pending />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
