import React, { useRef, useEffect } from 'react';
import { MessageBubble } from './MessageBubble';
import { ChatInput } from './ChatInput';
import { AgentStatus } from './AgentStatus';
import { ActionApproval } from './ActionApproval';
import './ChatArea.css';

export const ChatArea = ({
  messages = [],
  onSend,
  isStreaming,
  streamingContent,
  agentSteps = [],
  agentComplete,
  agentError,
  interruptData,
  onActionDecision,
  isResuming,
}) => {
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent, agentSteps, interruptData]);

  const isEmpty = messages.length === 0 && !isStreaming && agentSteps.length === 0 && !interruptData;
  const isInputDisabled = isStreaming || isResuming || !!interruptData || (agentSteps.length > 0 && !agentComplete && !agentError);

  return (
    <div className="chat-area-container">
      <div className="chat-messages-area">
        {isEmpty ? (
          <div className="welcome-state">
            <h1 className="welcome-title">🤖 ClientIQ</h1>
            <p className="welcome-subtitle">Ask me anything about your customers</p>
          </div>
        ) : (
          <div className="messages-list">
            {messages.map((msg, idx) => (
              <MessageBubble key={idx} role={msg.role} content={msg.content} />
            ))}
            
            {(agentSteps.length > 0 || isStreaming) && (
              <div className="streaming-section">
                <AgentStatus 
                  steps={agentSteps} 
                  isComplete={agentComplete} 
                  hasError={agentError} 
                />
                {isStreaming && streamingContent && (
                  <MessageBubble role="assistant" content={streamingContent} />
                )}
              </div>
            )}

            {/* HITL Action Approval UI */}
            {interruptData && (
              <ActionApproval
                interruptData={interruptData}
                onDecision={onActionDecision}
                isSubmitting={isResuming}
              />
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>
      
      <ChatInput onSend={onSend} disabled={isInputDisabled} />
    </div>
  );
};
