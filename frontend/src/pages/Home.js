import React, { useState, useEffect, useCallback } from 'react';
import Sidebar from '../components/Sidebar';
import PostCard from '../components/PostCard';
import PostComposer from '../components/PostComposer';
import { useAuth, API } from '../App';

export default function Home() {
  const { user, authFetch } = useAuth();
  const [posts, setPosts] = useState([]);
  const [authors, setAuthors] = useState({});
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [tab, setTab] = useState('for-you');

  const fetchAuthors = async (posts) => {
    const ids = [...new Set(posts.map(p => p.user_id).filter(id => !authors[id]))];
    const results = {};
    await Promise.all(ids.map(async (id) => {
      try {
        const res = await authFetch(`${API.users}/users/${id}`);
        if (res.ok) results[id] = await res.json();
      } catch {}
    }));
    setAuthors(prev => ({ ...prev, ...results }));
  };

  const fetchFeed = useCallback(async (pageNum = 1, feedTab = tab, reset = false) => {
    setLoading(true);
    try {
      const endpoint = feedTab === 'trending'
        ? `${API.feed}/feed/trending?page=${pageNum}&limit=10`
        : `${API.feed}/feed?page=${pageNum}&limit=10`;

      const res = await authFetch(endpoint);
      if (!res.ok) return;
      const data = await res.json();
      const newPosts = data.posts || [];

      setPosts(prev => reset ? newPosts : [...prev, ...newPosts]);
      setHasMore(data.has_more);
      await fetchAuthors(newPosts);
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  }, [tab]);

  useEffect(() => {
    setPage(1);
    setPosts([]);
    fetchFeed(1, tab, true);
  }, [tab]);

  const handlePostCreated = (newPost) => {
    setPosts(prev => [newPost, ...prev]);
    fetchAuthors([newPost]);
  };

  const handleDelete = (postId) => {
    setPosts(prev => prev.filter(p => (p._id || p.post_id) !== postId));
  };

  const loadMore = () => {
    const next = page + 1;
    setPage(next);
    fetchFeed(next, tab);
  };

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <div className="page-container">
          <div className="page-header">
            <h1 className="page-title">Feed</h1>
          </div>

          <PostComposer onPostCreated={handlePostCreated} user={user} />

          <div className="tabs">
            <button className={`tab ${tab === 'for-you' ? 'active' : ''}`} onClick={() => setTab('for-you')}>
              For You
            </button>
            <button className={`tab ${tab === 'trending' ? 'active' : ''}`} onClick={() => setTab('trending')}>
              Trending
            </button>
          </div>

          {loading && posts.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '60px 0', color: 'var(--text-muted)' }}>
              <div className="spinner" style={{ margin: '0 auto 16px' }} />
              Loading feed...
            </div>
          ) : posts.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">📭</div>
              <h3>Your feed is empty</h3>
              <p>Follow some people or create your first post!</p>
            </div>
          ) : (
            <>
              {posts.map(post => (
                <PostCard
                  key={post._id || post.post_id}
                  post={post}
                  onDelete={handleDelete}
                  authorData={authors[post.user_id]}
                />
              ))}
              {hasMore && (
                <button
                  className="btn btn-secondary btn-full"
                  onClick={loadMore}
                  disabled={loading}
                  style={{ marginTop: 8 }}
                >
                  {loading ? 'Loading...' : 'Load more'}
                </button>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}
