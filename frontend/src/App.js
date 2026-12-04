import "./App.css";

import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";

import SideBar from "./components/SideBar";
import Configurations from "./pages/Configurations";
import Jobs from "./pages/Jobs";
import Cluster from "./pages/Cluster";
import { ThemeProvider } from "./contexts/ThemeContext";

function App() {
  return (
    <ThemeProvider>
      <div className="App-outer font-montserrat">
        <BrowserRouter>
          <SideBar />
          <main className="App flex justify-around">
            <Routes>
              <Route path="/" element={<Configurations />} />
              <Route path="/jobs" element={<Jobs />} />
              <Route path="/cluster" element={<Cluster />} />
            </Routes>
          </main>
        </BrowserRouter>
      </div>
    </ThemeProvider>
  );
}

export default App;
