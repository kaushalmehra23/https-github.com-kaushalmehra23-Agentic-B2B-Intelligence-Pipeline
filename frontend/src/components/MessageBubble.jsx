import React from 'react';
import { User, Bot } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import './MessageBubble.css';

export const MessageBubble = ({ role, content }) => {
  const isUser = role === 'user';

  return (
    <div className={`message-bubble-wrapper ${isUser ? 'user' : 'assistant'}`}>
      <div className="message-icon">
        {isUser ? <User size={18} /> : <Bot size={18} />}
      </div>
      <div className="message-content-bubble">
        {isUser ? (
          <div className="message-text">{content}</div>
        ) : (
          <div className="message-markdown">
            <ReactMarkdown>{content}</ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
};
