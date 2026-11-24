import React from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, User, LogOut } from 'lucide-react';
import './AccountPage.css';

const AccountPage = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const getInitials = (name) => {
    if (!name) return 'U';
    return name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase();
  };

  return (
    <div className="account-page-container">
      <div className="account-content">
        <div className="account-header">
          <Link to="/" className="back-link">
            <ArrowLeft size={20} />
          </Link>
          <h2>Account</h2>
        </div>

        <div className="account-card profile-card">
          <div className="avatar-circle">
            {getInitials(user?.name || user?.username)}
          </div>
          <div className="profile-info">
            <h3>{user?.name || 'User'}</h3>
            <p className="username">@{user?.username || 'username'}</p>
            <p className="email">{user?.email || 'user@example.com'}</p>
          </div>
        </div>

        <div className="account-card session-card">
          <div className="session-info">
            <div className="status-dot"></div>
            <span>Active Session</span>
          </div>
          <button className="logout-btn" onClick={handleLogout}>
            <LogOut size={16} />
            Logout
          </button>
        </div>
      </div>
    </div>
  );
};

export default AccountPage;
