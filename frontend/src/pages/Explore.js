import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import PostCard from '../components/PostCard';
import { useAuth, API } from '../App';

export default function Explore() {
  const { authFetch } = useAuth();
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [users, setUsers] = useState([]);
  const [posts, setPosts] = useState([]);
  const [authors, setAuthors] = useState({});
  const [tab, setTab] = useState('posts');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchExplorePosts();
  }, []);

  const fetchExplorePosts = async () => {
    setLoading(true);
    try {
      const res = await authFetch(`${API.feed}/feed/explore?page=1&limit=20`);
      if (res.ok) {
        const data = await res.json();
        setPosts(data.posts || []);
        // Fetch authors
        const ids = [...new Set((data.posts || []).map(p => p.user_id))];
        const authorMap = {};
        await Promise.all(ids.map(async id => {
          try {
            const r = await authFetch(`${API.users}/users/${id}`);
            if (r.ok) authorMap[id] = await r.json();
          } catch {}
        }));
        setAuthors(authorMap);
      }
    } catch {}
    setLoading(false);
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) return;
    setLoading(true);
    try {
      const res = await authFetch(`${API.users}/users?q=${encodeURIComponent(searchQuery)}`);
      if (res.ok) {
        setUsers(await res.json());
        setTab('users');
      }
    } catch {}
    setLoading(false);
  };

  const handleFollow = async (userId) => {
    try {
      await authFetch(`${API.users}/users/${userId}/follow`, { method: 'POST' });
    } catch {}
  };

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <div className="page-container">
          <div className="page-header">
            <h1 className="page-title">Explore</h1>
          </div>

          <div style={{ display: 'flex', gap: 8, marginBottom: 20 }}>
            <input
              className="form-input"
              placeholder="Search users, hashtags..."
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSearch()}
              style={{ flex: 1 }}
            />
            <button className="btn btn-primary" onClick={handleSearch}>Search</button>
          </div>

          <div className="tabs">
            <button className={`tab ${tab === 'posts' ? 'active' : ''}`} onClick={() => setTab('posts')}>Discover Posts</button>
            <button className={`tab ${tab === 'users' ? 'active' : ''}`} onClick={() => setTab('users')}>People</button>
          </div>

          {loading && (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <div className="spinner" style={{ margin: '0 auto' }} />
            </div>
          )}

          {!loading && tab === 'posts' && (
            posts.length === 0
              ? <div className="empty-state"><div className="empty-state-icon">🌍</div><h3>Nothing to explore</h3></div>
              : posts.map(post => (
                  <PostCard key={post._id || post.post_id} post={post} authorData={authors[post.user_id]} />
                ))
          )}

          {!loading && tab === 'users' && (
            users.length === 0
              ? <div className="empty-state"><div className="empty-state-icon">👥</div><h3>No users found</h3><p>Try a different search</p></div>
              : <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {users.map(u => (
                    <div key={u._id} className="user-card">
                      <div
                        className="avatar"
                        style={{ cursor: 'pointer' }}
                        onClick={() => navigate(`/profile/${u._id}`)}
                      >
                        {u.name?.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2)}
                      </div>
                      <div style={{ flex: 1 }}>
                        <div className="user-card-name" style={{ cursor: 'pointer' }} onClick={() => navigate(`/profile/${u._id}`)}>
                          {u.name}
                        </div>
                        <div className="user-card-bio">{u.bio || 'No bio'} · {u.followers?.length || 0} followers</div>
                      </div>
                      <button className="btn btn-primary btn-sm" onClick={() => handleFollow(u._id)}>Follow</button>
                    </div>
                  ))}
                </div>
          )}
        </div>
      </main>
    </div>
  );
}
