import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth, API } from '../App';

const HeartIcon = ({ filled }) => (
  <svg viewBox="0 0 24 24" fill={filled ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2">
    <path d="M20.84 4.61a5.5 5.5 0 00-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 00-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 000-7.78z"/>
  </svg>
);

const CommentIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
  </svg>
);

const ShareIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/>
    <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>
  </svg>
);

const TrashIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 01-2 2H8a2 2 0 01-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>
  </svg>
);

function formatTime(dateStr) {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = (now - date) / 1000;
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h`;
  return date.toLocaleDateString();
}

function renderContent(text) {
  if (!text) return null;
  const parts = text.split(/(#\w+)/g);
  return parts.map((part, i) =>
    part.startsWith('#')
      ? <span key={i} className="post-hashtag">{part}</span>
      : <span key={i}>{part}</span>
  );
}

export default function PostCard({ post, onDelete, authorData }) {
  const { user, authFetch } = useAuth();
  const navigate = useNavigate();
  const [liked, setLiked] = useState(post.liked_by_me);
  const [likeCount, setLikeCount] = useState(post.like_count || 0);
  const [showComments, setShowComments] = useState(false);
  const [comments, setComments] = useState([]);
  const [commentText, setCommentText] = useState('');
  const [commentCount, setCommentCount] = useState(post.comment_count || 0);
  const [loadingComments, setLoadingComments] = useState(false);

  const isOwner = user?.user_id === post.user_id;
  const initials = authorData?.name?.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';

  const handleLike = async () => {
    const prev = liked;
    setLiked(!liked);
    setLikeCount(c => liked ? c - 1 : c + 1);
    try {
      await authFetch(`${API.posts}/posts/${post._id || post.post_id}/like`, { method: 'POST' });
    } catch {
      setLiked(prev);
      setLikeCount(c => prev ? c + 1 : c - 1);
    }
  };

  const handleToggleComments = async () => {
    setShowComments(!showComments);
    if (!showComments && comments.length === 0) {
      setLoadingComments(true);
      try {
        const res = await authFetch(`${API.posts}/posts/${post._id || post.post_id}/comments`);
        if (res.ok) setComments(await res.json());
      } catch {}
      setLoadingComments(false);
    }
  };

  const handleComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    try {
      const res = await authFetch(`${API.posts}/posts/${post._id || post.post_id}/comments`, {
        method: 'POST',
        body: JSON.stringify({ text: commentText })
      });
      if (res.ok) {
        const newComment = await res.json();
        setComments(prev => [newComment, ...prev]);
        setCommentCount(c => c + 1);
        setCommentText('');
      }
    } catch {}
  };

  const handleDelete = async () => {
    if (!window.confirm('Delete this post?')) return;
    try {
      await authFetch(`${API.posts}/posts/${post._id || post.post_id}`, { method: 'DELETE' });
      onDelete && onDelete(post._id || post.post_id);
    } catch {}
  };

  return (
    <article className="post-card">
      <div className="post-header">
        <div className="avatar" onClick={() => navigate(`/profile/${post.user_id}`)}>
          {authorData?.profile_picture
            ? <img src={authorData.profile_picture} alt="" style={{ width: '100%', height: '100%', borderRadius: '50%', objectFit: 'cover' }} />
            : initials}
        </div>
        <div style={{ flex: 1 }}>
          <div className="post-author-name" onClick={() => navigate(`/profile/${post.user_id}`)}>
            {authorData?.name || 'User'}
          </div>
          <div className="post-time">{formatTime(post.created_at)}</div>
        </div>
        {isOwner && (
          <button className="action-btn" onClick={handleDelete} title="Delete post">
            <TrashIcon />
          </button>
        )}
      </div>

      <div className="post-content">{renderContent(post.content)}</div>

      {post.media_url && (
        post.media_type === 'video'
          ? <video src={post.media_url} className="post-media" controls />
          : <img src={post.media_url} alt="Post media" className="post-media" />
      )}

      <div className="post-actions">
        <button className={`action-btn ${liked ? 'liked' : ''}`} onClick={handleLike}>
          <HeartIcon filled={liked} />
          {likeCount > 0 && likeCount}
        </button>
        <button className="action-btn" onClick={handleToggleComments}>
          <CommentIcon />
          {commentCount > 0 && commentCount}
        </button>
        <button className="action-btn" onClick={() => navigator.clipboard?.writeText(window.location.href)}>
          <ShareIcon />
        </button>
      </div>

      {showComments && (
        <div className="comments-section">
          <form onSubmit={handleComment} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
            <input
              className="form-input"
              placeholder="Write a comment..."
              value={commentText}
              onChange={e => setCommentText(e.target.value)}
              style={{ flex: 1 }}
            />
            <button type="submit" className="btn btn-primary btn-sm">Post</button>
          </form>

          {loadingComments && <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>Loading...</div>}

          {comments.map(c => (
            <div key={c._id} className="comment-item">
              <div className="avatar" style={{ width: 32, height: 32, fontSize: 12 }}>?</div>
              <div className="comment-bubble">
                <div className="comment-author">{c.user_id?.slice(0, 8)}...</div>
                <div className="comment-text">{c.text}</div>
              </div>
            </div>
          ))}

          {!loadingComments && comments.length === 0 && (
            <div style={{ color: 'var(--text-muted)', fontSize: 13 }}>No comments yet</div>
          )}
        </div>
      )}
    </article>
  );
}
