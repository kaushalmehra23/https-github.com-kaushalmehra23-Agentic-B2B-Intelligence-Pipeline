import React, { useState } from 'react';
import { Check, X, Pencil, Mail, Ticket, Shield, ShieldAlert, ShieldOff, ChevronDown, ChevronUp } from 'lucide-react';
import './ActionApproval.css';

const ACTION_ICONS = {
  draft_email: Mail,
  update_ticket: Ticket,
};

const TIER_META = {
  1: { label: 'Fully Reversible', icon: Shield, className: 'tier-safe' },
  2: { label: 'Semi-Reversible', icon: ShieldAlert, className: 'tier-caution' },
  3: { label: 'Irreversible', icon: ShieldOff, className: 'tier-danger' },
};

const ActionCard = ({ action, criticReview, currentDecision, onApprove, onReject, onEdit, isSubmitting }) => {
  const [expanded, setExpanded] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editedAction, setEditedAction] = useState(action);

  const Icon = ACTION_ICONS[action.action_type] || Ticket;
  const tier = TIER_META[action.reversibility_tier] || TIER_META[1];
  const TierIcon = tier.icon;

  const handleEditSave = () => {
    onEdit(editedAction);
    setEditing(false);
  };

  const handleFieldChange = (field, value) => {
    setEditedAction((prev) => ({ ...prev, [field]: value }));
  };

  return (
    <div className="action-card fade-in">
      {/* ── Header ── */}
      <div className="action-card-header" onClick={() => setExpanded(!expanded)}>
        <div className="action-header-left">
          <div className="action-icon-wrapper">
            <Icon size={18} />
          </div>
          <div className="action-header-info">
            <span className="action-type-label">
              {action.action_type === 'draft_email' ? 'Draft Email' : 'Update Ticket'}
            </span>
            <span className={`action-tier-badge ${tier.className}`}>
              <TierIcon size={12} />
              {tier.label}
            </span>
          </div>
        </div>
        <div className="action-header-right">
          <div className="confidence-badge">
            <span className="confidence-value">{Math.round(action.confidence * 100)}%</span>
            <span className="confidence-label">confidence</span>
          </div>
          <button className="expand-toggle" type="button">
            {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          </button>
        </div>
      </div>

      {/* ── Body ── */}
      <div className={`action-card-body ${expanded ? 'expanded' : 'collapsed'}`}>
        {/* Rationale */}
        <div className="action-section">
          <span className="section-label">Rationale</span>
          <p className="section-text">{action.rationale}</p>
        </div>

        {/* Critic Review */}
        {criticReview && (
          <div className={`critic-review-inline ${criticReview.approved ? 'approved' : 'flagged'}`}>
            <span className="critic-badge">
              {criticReview.approved ? <Check size={12} /> : <X size={12} />}
              Critic {criticReview.approved ? 'Approved' : 'Flagged'}
            </span>
            <p className="critic-reasoning">{criticReview.reasoning}</p>
            {criticReview.issues?.length > 0 && (
              <ul className="critic-issues">
                {criticReview.issues.map((issue, i) => (
                  <li key={i}>{issue}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* Action-specific details */}
        {action.action_type === 'draft_email' && (
          <div className="action-details">
            <div className="detail-row">
              <span className="detail-label">To</span>
              {editing ? (
                <input
                  className="detail-edit-input"
                  value={Array.isArray(editedAction.to_email) ? editedAction.to_email.join(', ') : editedAction.to_email}
                  onChange={(e) => handleFieldChange('to_email', e.target.value.split(',').map(s => s.trim()))}
                />
              ) : (
                <span className="detail-value">{(action.to_email || []).join(', ')}</span>
              )}
            </div>
            <div className="detail-row">
              <span className="detail-label">Subject</span>
              {editing ? (
                <input
                  className="detail-edit-input"
                  value={editedAction.subject}
                  onChange={(e) => handleFieldChange('subject', e.target.value)}
                />
              ) : (
                <span className="detail-value">{action.subject}</span>
              )}
            </div>
            <div className="detail-row detail-row-body">
              <span className="detail-label">Body</span>
              {editing ? (
                <textarea
                  className="detail-edit-textarea"
                  value={editedAction.body}
                  onChange={(e) => handleFieldChange('body', e.target.value)}
                  rows={5}
                />
              ) : (
                <div className="detail-body-text">{action.body}</div>
              )}
            </div>
          </div>
        )}

        {action.action_type === 'update_ticket' && (
          <div className="action-details">
            <div className="detail-row">
              <span className="detail-label">Ticket ID</span>
              <span className="detail-value mono">{action.ticket_id}</span>
            </div>
            <div className="detail-row">
              <span className="detail-label">New Status</span>
              {editing ? (
                <input
                  className="detail-edit-input"
                  value={editedAction.new_status}
                  onChange={(e) => handleFieldChange('new_status', e.target.value)}
                />
              ) : (
                <span className="detail-value status-tag">{action.new_status}</span>
              )}
            </div>
            {action.internal_note && (
              <div className="detail-row">
                <span className="detail-label">Internal Note</span>
                {editing ? (
                  <textarea
                    className="detail-edit-textarea"
                    value={editedAction.internal_note || ''}
                    onChange={(e) => handleFieldChange('internal_note', e.target.value)}
                    rows={3}
                  />
                ) : (
                  <span className="detail-value">{action.internal_note}</span>
                )}
              </div>
            )}
          </div>
        )}

        {/* Action buttons */}
        <div className="action-buttons">
          {editing ? (
            <>
              <button className="action-btn btn-approve" onClick={handleEditSave} disabled={isSubmitting}>
                <Check size={14} />
                Save & Approve
              </button>
              <button className="action-btn btn-cancel" onClick={() => { setEditing(false); setEditedAction(action); }}>
                <X size={14} />
                Cancel
              </button>
            </>
          ) : (
            <>
              <button 
                className={`action-btn btn-approve ${currentDecision?.type === 'approve' || currentDecision?.type === 'edit' ? 'selected' : ''}`} 
                onClick={() => onApprove()} 
                disabled={isSubmitting}
                style={currentDecision?.type === 'approve' || currentDecision?.type === 'edit' ? { background: 'rgba(52, 211, 153, 0.2)', borderColor: 'rgba(52, 211, 153, 0.4)' } : {}}
              >
                <Check size={14} />
                {currentDecision?.type === 'edit' ? 'Edited & Approved' : (currentDecision?.type === 'approve' ? 'Approved' : 'Approve')}
              </button>
              <button 
                className="action-btn btn-edit" 
                onClick={() => setEditing(true)} 
                disabled={isSubmitting}
              >
                <Pencil size={14} />
                Edit
              </button>
              <button 
                className={`action-btn btn-reject ${currentDecision?.type === 'reject' ? 'selected' : ''}`} 
                onClick={() => onReject()} 
                disabled={isSubmitting}
                style={currentDecision?.type === 'reject' ? { background: 'rgba(248, 113, 113, 0.2)', borderColor: 'rgba(248, 113, 113, 0.4)' } : {}}
              >
                <X size={14} />
                {currentDecision?.type === 'reject' ? 'Rejected' : 'Reject'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export const ActionApproval = ({ interruptData, onDecision, isSubmitting }) => {
  const actions = interruptData?.actions || [];
  const [decisions, setDecisions] = useState({});

  if (actions.length === 0) return null;

  const handleCardDecision = (actionIndex, decision) => {
    setDecisions((prev) => ({
      ...prev,
      [actionIndex]: decision,
    }));
  };

  const handleSubmitAll = () => {
    // Fill in default 'reject' for any action not explicitly decided
    const finalDecisions = actions.map((item) => {
      const idx = item.action.action_index;
      if (decisions[idx]) return decisions[idx];
      return { type: 'reject', action_index: idx };
    });
    
    onDecision(finalDecisions);
  };

  const allDecided = actions.every((a) => decisions[a.action.action_index]);

  return (
    <div className="action-approval-container fade-in">
      <div className="approval-header">
        <div className="approval-header-icon">
          <Shield size={20} />
        </div>
        <div className="approval-header-text">
          <h3 className="approval-title">Actions Require Your Approval</h3>
          <p className="approval-subtitle">
            Review {actions.length} proposed action{actions.length > 1 ? 's' : ''} before they are included in the final report.
          </p>
        </div>
      </div>

      <div className="action-cards-list">
        {actions.map((item, index) => {
          const actionIdx = item.action.action_index;
          const currentDecision = decisions[actionIdx];
          
          return (
            <ActionCard
              key={index}
              action={item.action}
              criticReview={{
                approved: item.critic_approved,
                reasoning: item.critic_reasoning,
                issues: item.critic_issues || [],
              }}
              currentDecision={currentDecision}
              isSubmitting={isSubmitting}
              onApprove={() =>
                handleCardDecision(actionIdx, {
                  type: 'approve',
                  action_index: actionIdx,
                })
              }
              onReject={() =>
                handleCardDecision(actionIdx, {
                  type: 'reject',
                  action_index: actionIdx,
                })
              }
              onEdit={(editedAction) =>
                handleCardDecision(actionIdx, {
                  type: 'edit',
                  action_index: actionIdx,
                  changes: editedAction,
                })
              }
            />
          );
        })}
      </div>
      
      <div className="approval-footer" style={{ padding: '1rem 1.25rem', borderTop: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)' }}>
          {Object.keys(decisions).length} of {actions.length} decisions made (Undecided actions will be rejected)
        </span>
        <button 
          className="action-btn btn-approve" 
          onClick={handleSubmitAll} 
          disabled={isSubmitting}
          style={{ padding: '0.6rem 1.2rem' }}
        >
          <Check size={16} />
          Submit All Decisions
        </button>
      </div>
    </div>
  );
};
