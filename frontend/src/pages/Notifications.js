import React, { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import { useAuth, API } from '../App';

function formatTime(dateStr) {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = (now - date) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return date.toLocaleDateString();
}

const typeEmoji = { like: '❤️', comment: '💬', follow: '👤', mention: '@' };

export default function Notifications() {
  const { authFetch } = useAuth();
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchNotifications();
  }, []);

  const fetchNotifications = async () => {
    try {
      const res = await authFetch(`${API.notifications}/notifications`);
      if (res.ok) setNotifications(await res.json());
    } catch {}
    setLoading(false);
  };

  const markAllRead = async () => {
    try {
      await authFetch(`${API.notifications}/notifications/mark-read`, { method: 'POST' });
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true })));
    } catch {}
  };

  const unreadCount = notifications.filter(n => !n.is_read).length;

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <div className="page-container">
          <div className="page-header">
            <h1 className="page-title">Notifications</h1>
            {unreadCount > 0 && (
              <button className="btn btn-ghost btn-sm" onClick={markAllRead}>
                Mark all read ({unreadCount})
              </button>
            )}
          </div>

          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {loading ? (
              <div style={{ textAlign: 'center', padding: 60 }}>
                <div className="spinner" style={{ margin: '0 auto' }} />
              </div>
            ) : notifications.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-icon">🔔</div>
                <h3>No notifications yet</h3>
                <p>When someone likes, comments, or follows you, you'll see it here.</p>
              </div>
            ) : (
              notifications.map(n => (
                <div key={n._id} className={`notif-item ${!n.is_read ? 'unread' : ''}`}>
                  <span style={{ fontSize: 20 }}>{typeEmoji[n.type] || '🔔'}</span>
                  <div className="notif-content">{n.message}</div>
                  {!n.is_read && <div className="notif-dot" />}
                  <div className="notif-time">{formatTime(n.created_at)}</div>
                </div>
              ))
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
