import React, { useState, useEffect } from 'react';
import { ChevronDown, ChevronUp, Loader2, CheckCircle2, AlertCircle } from 'lucide-react';
import './AgentStatus.css';

const NODE_NAMES = {
  orchestrator: 'Classifying query...',
  customer_data_retriever: 'Retrieving customer data...',
  tools: 'Querying database...',
  collect_tool_result: 'Collecting results...',
  analyst: 'Analyzing data...',
  action_planner: 'Planning actions...',
  critic: 'Reviewing quality...',
  hitl_node: 'Awaiting your approval...',
  final_report_node: 'Generating report...'
};

export const AgentStatus = ({ steps = [], isComplete, hasError }) => {
  const [isExpanded, setIsExpanded] = useState(true);

  useEffect(() => {
    if (steps.length > 0 && !isComplete && !hasError) {
      setIsExpanded(true);
    } else if (isComplete) {
      setTimeout(() => setIsExpanded(false), 2000);
    }
  }, [steps.length, isComplete, hasError]);

  if (steps.length === 0 && !isComplete && !hasError) return null;

  return (
    <div className={`agent-status-panel ${hasError ? 'error' : ''}`}>
      <div 
        className="agent-status-header"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <span className="status-title">
          {hasError ? <AlertCircle size={16} className="error-icon" /> : null}
          Agent Workflow
        </span>
        <button className="status-toggle">
          {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </button>
      </div>

      <div className={`agent-status-content ${isExpanded ? 'expanded' : 'collapsed'}`}>
        <div className="steps-list">
          {steps.map((step, index) => {
            const isLast = index === steps.length - 1;
            const isDone = !isLast || isComplete;
            return (
              <div key={index} className={`step-item ${isDone ? 'done' : 'active'}`}>
                <div className="step-indicator">
                  {isDone ? (
                    <CheckCircle2 size={16} className="check-icon" />
                  ) : hasError ? (
                    <AlertCircle size={16} className="error-icon" />
                  ) : (
                    <Loader2 size={16} className="spinner-icon" />
                  )}
                </div>
                <div className="step-details">
                  <span className="step-node">{NODE_NAMES[step.node] || step.node}</span>
                  {step.message && <span className="step-message">{step.message}</span>}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
