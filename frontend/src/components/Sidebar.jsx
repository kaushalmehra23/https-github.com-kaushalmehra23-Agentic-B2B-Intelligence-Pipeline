import React, { useState } from 'react';
import { User, Plus, LogOut, Menu, X, MessageSquare } from 'lucide-react';
import { Link } from 'react-router-dom';
import './Sidebar.css';

export const Sidebar = ({
  conversations = [],
  activeConvId,
  onNewChat,
  onSelectConversation,
  onLogout,
  username = 'User'
}) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <button className="sidebar-toggle-mobile" onClick={() => setIsOpen(!isOpen)}>
        {isOpen ? <X size={20} /> : <Menu size={20} />}
      </button>
      
      <div className={`sidebar ${isOpen ? 'open' : ''}`}>
        <div className="sidebar-header">
          <div className="user-info">
            <User size={20} />
            <span className="username">{username}</span>
          </div>
          <button className="new-chat-btn" onClick={() => { onNewChat(); setIsOpen(false); }}>
            <Plus size={16} />
            <span>New Chat</span>
          </button>
        </div>

        <div className="conversation-list">
          {conversations.map(conv => (
            <button
              key={conv.id}
              className={`conv-item ${activeConvId === conv.id ? 'active' : ''}`}
              onClick={() => { onSelectConversation(conv.id); setIsOpen(false); }}
            >
              <MessageSquare size={16} />
              <span className="conv-title">{conv.title || 'Untitled Chat'}</span>
            </button>
          ))}
        </div>

        <div className="sidebar-footer">
          <Link to="/account" className="footer-link">
            <User size={18} />
            <span>Account</span>
          </Link>
          <button className="logout-btn" onClick={onLogout}>
            <LogOut size={18} />
            <span>Logout</span>
          </button>
        </div>
      </div>
      {isOpen && <div className="sidebar-overlay" onClick={() => setIsOpen(false)} />}
    </>
  );
};
