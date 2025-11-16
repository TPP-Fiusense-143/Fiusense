import React from "react";
import { Link } from "react-router-dom";
import { UserButton } from "@clerk/clerk-react";

const DashboardLayout = ({ children }) => {
  return (
    <div className="layout-wrapper layout-content-navbar">
      <div className="layout-container">
        {/* Sidebar */}
        <aside id="layout-menu" className="layout-menu menu-vertical menu bg-menu-theme">
          <div className="app-brand demo">
            <Link to="/" className="app-brand-link">
              <span className="app-brand-text demo menu-text fw-bold">Fiusense</span>
            </Link>
          </div>

          <ul className="menu-inner py-1">
            <li className="menu-item">
              <Link to="/" className="menu-link">
                <i className="menu-icon tf-icons ti ti-camera"></i>
                <div>Camera</div>
              </Link>
            </li>
            <li className="menu-item">
              <Link to="/upload" className="menu-link">
                <i className="menu-icon tf-icons ti ti-upload"></i>
                <div>Upload Video</div>
              </Link>
            </li>
            <li className="menu-item active">
              <Link to="/dashboard" className="menu-link">
                <i className="menu-icon tf-icons ti ti-home"></i>
                <div>Dashboard</div>
              </Link>
            </li>
          </ul>
        </aside>

        {/* Contenido principal */}
        <div className="layout-page">
          <nav className="layout-navbar container-xxl navbar navbar-expand-xl navbar-detached align-items-center bg-navbar-theme">
            <div className="navbar-nav-right d-flex align-items-center ms-auto">
              <UserButton />
            </div>
          </nav>

          <div className="content-wrapper">
            <div className="container-xxl flex-grow-1 container-p-y">
              {children}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardLayout;
