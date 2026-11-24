import { useState, useRef, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Sidebar } from '../components/Sidebar';
import { ChatArea } from '../components/ChatArea';
import * as api from '../api/client';
import './ChatPage.css';

export default function ChatPage() {
  const { user, conversations, addConversation, logout } = useAuth();
  const navigate = useNavigate();

  const [messages, setMessages] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [threadId, setThreadId] = useState(null);

  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [agentSteps, setAgentSteps] = useState([]);
  const [agentComplete, setAgentComplete] = useState(false);
  const [agentError, setAgentError] = useState(null);

  // HITL interrupt state
  const [interruptData, setInterruptData] = useState(null);
  const [isResuming, setIsResuming] = useState(false);

  // Use ref to accumulate streaming content (avoids stale closure)
  const streamRef = useRef('');
  const abortRef = useRef(null);

  const handleNewChat = useCallback(async () => {
    try {
      const data = await api.newChat();
      const tid = data.thread_id;
      setThreadId(tid);
      setActiveConvId(tid);
      setMessages([]);
      setStreamingContent('');
      setAgentSteps([]);
      setAgentComplete(false);
      setAgentError(null);
      setInterruptData(null);
      setIsResuming(false);
      addConversation({
        id: tid,
        title: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });
    } catch (err) {
      console.error('Failed to create new chat:', err);
    }
  }, [addConversation]);

  const handleSelectConversation = useCallback(async (convId) => {
    try {
      const conv = await api.getConversation(convId);
      setMessages(conv.messages || []);
      setActiveConvId(convId);
      setThreadId(convId);
      setStreamingContent('');
      setAgentSteps([]);
      setAgentComplete(false);
      setAgentError(null);
      setInterruptData(null);
      setIsResuming(false);
    } catch (err) {
      console.error('Failed to load conversation:', err);
    }
  }, []);

  // Shared SSE callbacks factory (used by both send and resume)
  const makeStreamCallbacks = useCallback(() => ({
    onStatus: (status) => {
      setAgentSteps((prev) => [...prev, status]);
    },
    onToken: (token) => {
      streamRef.current += token;
      setStreamingContent(streamRef.current);
    },
    onDone: () => {
      const finalContent = streamRef.current;
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: finalContent },
      ]);
      setIsStreaming(false);
      setStreamingContent('');
      setAgentComplete(true);
      setInterruptData(null);
    },
    onError: (errMsg) => {
      setAgentError(errMsg || 'An error occurred');
      setIsStreaming(false);
      setIsResuming(false);
    },
    onInterrupt: (data) => {
      // Graph paused for human approval
      setIsStreaming(false);
      setInterruptData(data);
    },
  }), []);

  const handleSend = useCallback(async (text) => {
    let currentThreadId = threadId;

    // Create a new thread if none exists
    if (!currentThreadId) {
      try {
        const data = await api.newChat();
        currentThreadId = data.thread_id;
        setThreadId(currentThreadId);
        setActiveConvId(currentThreadId);
        addConversation({
          id: currentThreadId,
          title: text.length > 40 ? text.slice(0, 40) + '…' : text,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        });
      } catch (err) {
        console.error('Failed to create chat:', err);
        return;
      }
    }

    // Add user message immediately
    setMessages((prev) => [...prev, { role: 'user', content: text }]);

    // Reset streaming state
    setIsStreaming(true);
    setStreamingContent('');
    setAgentSteps([]);
    setAgentComplete(false);
    setAgentError(null);
    setInterruptData(null);
    streamRef.current = '';

    // Start streaming
    abortRef.current = api.streamChat(text, currentThreadId, makeStreamCallbacks());
  }, [threadId, addConversation, makeStreamCallbacks]);

  const handleActionDecision = useCallback(async (decision) => {
    if (!threadId) return;

    setIsResuming(true);
    setIsStreaming(true);
    setStreamingContent('');
    setAgentSteps([]);
    setAgentComplete(false);
    setAgentError(null);
    streamRef.current = '';

    // Clear interrupt UI — decision has been made
    setInterruptData(null);

    abortRef.current = api.resumeChat(threadId, decision, makeStreamCallbacks());
  }, [threadId, makeStreamCallbacks]);

  const handleLogout = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    logout();
    navigate('/login');
  }, [logout, navigate]);

  return (
    <div className="chat-page-container">
      <Sidebar
        conversations={conversations || []}
        activeConvId={activeConvId}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onLogout={handleLogout}
        username={user?.username}
      />
      <div className="chat-main-area">
        <ChatArea
          messages={messages}
          onSend={handleSend}
          isStreaming={isStreaming}
          streamingContent={streamingContent}
          agentSteps={agentSteps}
          agentComplete={agentComplete}
          agentError={agentError}
          interruptData={interruptData}
          onActionDecision={handleActionDecision}
          isResuming={isResuming}
        />
      </div>
    </div>
  );
}
