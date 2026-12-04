import React from "react";
import { NavLink } from "react-router-dom";
import { IoMdSettings } from "react-icons/io";
import { MdOutlineWorkOutline, MdOutlineViewModule, MdLightMode, MdDarkMode } from "react-icons/md";
import { useTheme } from "../contexts/ThemeContext";

const LINKS = [
  { to: "/", label: "Config", Icon: IoMdSettings, end: true },
  { to: "/jobs", label: "Jobs", Icon: MdOutlineWorkOutline },
  { to: "/cluster", label: "Cluster", Icon: MdOutlineViewModule },
];

function SideBar() {
  const { theme, toggleTheme } = useTheme();

  return (
    <nav className="bg-app-dark shadow-md h-screen flex flex-col gap-8 items-center py-6 lg:py-16 px-2 lg:px-3 shrink-0">
      {LINKS.map(({ to, label, Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) =>
            `flex flex-col items-center ease-in-out duration-200 ${
              isActive ? "text-app-yellow" : "text-app-gray hover:text-app-white"
            }`
          }
        >
          <Icon size={36} />
          <span className="text-xs">{label}</span>
        </NavLink>
      ))}

      <button
        type="button"
        onClick={toggleTheme}
        className="mt-auto flex flex-col items-center text-app-gray hover:text-app-yellow ease-in-out duration-200"
        title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      >
        {theme === "dark" ? <MdLightMode size={28} /> : <MdDarkMode size={28} />}
        <span className="text-xs">{theme === "dark" ? "Light" : "Dark"}</span>
      </button>
    </nav>
  );
}

export default SideBar;
