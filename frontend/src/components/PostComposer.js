import React, { useState, useRef } from 'react';
import { useAuth, API } from '../App';

const ImageIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
    <rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/>
    <polyline points="21 15 16 10 5 21"/>
  </svg>
);

const VideoIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
    <polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>
  </svg>
);

const HashIcon = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
    <line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/>
    <line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/>
  </svg>
);

export default function PostComposer({ onPostCreated, user }) {
  const { authFetch } = useAuth();
  const [content, setContent] = useState('');
  const [hashtags, setHashtags] = useState('');
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showHashtags, setShowHashtags] = useState(false);
  const fileRef = useRef();
  const videoRef = useRef();

  const initials = user?.name?.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';

  const handleFile = (e) => {
    const f = e.target.files[0];
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
  };

  const handleSubmit = async () => {
    if (!content.trim() && !file) return;
    setLoading(true);
    try {
      const form = new FormData();
      form.append('content', content);
      form.append('hashtags', hashtags);
      if (file) form.append('file', file);

      const res = await authFetch(`${API.posts}/posts`, {
        method: 'POST',
        headers: {},  // let browser set multipart boundary
        body: form
      });

      if (res.ok) {
        const post = await res.json();
        setContent('');
        setHashtags('');
        setFile(null);
        setPreview(null);
        setShowHashtags(false);
        onPostCreated && onPostCreated(post);
      }
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  };

  return (
    <div className="composer">
      <div className="composer-top">
        <div className="avatar">{initials}</div>
        <div style={{ flex: 1 }}>
          <textarea
            className="composer-input"
            placeholder="What's on your mind?"
            value={content}
            onChange={e => setContent(e.target.value)}
            rows={3}
          />

          {showHashtags && (
            <input
              className="form-input"
              placeholder="Add hashtags (e.g. coding, tech, news)"
              value={hashtags}
              onChange={e => setHashtags(e.target.value)}
              style={{ marginTop: 8 }}
            />
          )}

          {preview && (
            <div style={{ position: 'relative', marginTop: 10 }}>
              {file?.type.startsWith('video')
                ? <video src={preview} controls style={{ width: '100%', borderRadius: 8, maxHeight: 240, objectFit: 'cover' }} />
                : <img src={preview} alt="Preview" style={{ width: '100%', borderRadius: 8, maxHeight: 240, objectFit: 'cover' }} />}
              <button
                onClick={() => { setFile(null); setPreview(null); }}
                style={{ position: 'absolute', top: 8, right: 8, background: 'rgba(0,0,0,0.6)', border: 'none', color: '#fff', borderRadius: '50%', width: 28, height: 28, cursor: 'pointer' }}
              >✕</button>
            </div>
          )}
        </div>
      </div>

      <div className="composer-footer">
        <button className="composer-action" onClick={() => fileRef.current?.click()} title="Add image">
          <ImageIcon />
        </button>
        <button className="composer-action" onClick={() => videoRef.current?.click()} title="Add video">
          <VideoIcon />
        </button>
        <button className="composer-action" onClick={() => setShowHashtags(!showHashtags)} title="Add hashtags">
          <HashIcon />
        </button>

        <input ref={fileRef} type="file" accept="image/*" style={{ display: 'none' }} onChange={handleFile} />
        <input ref={videoRef} type="file" accept="video/*" style={{ display: 'none' }} onChange={handleFile} />

        <div style={{ flex: 1 }} />

        <span style={{ fontSize: 13, color: content.length > 450 ? 'var(--red)' : 'var(--text-muted)' }}>
          {content.length}/500
        </span>

        <button
          className="btn btn-primary btn-sm"
          onClick={handleSubmit}
          disabled={loading || (!content.trim() && !file) || content.length > 500}
        >
          {loading ? 'Posting...' : 'Post'}
        </button>
      </div>
    </div>
  );
}
