import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import PostCard from '../components/PostCard';
import { useAuth, API } from '../App';

export default function Profile() {
  const { userId } = useParams();
  const { user, authFetch } = useAuth();
  const [profile, setProfile] = useState(null);
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [following, setFollowing] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [bio, setBio] = useState('');
  const [name, setName] = useState('');

  const isOwn = user?.user_id === userId;

  useEffect(() => {
    fetchProfile();
    fetchPosts();
  }, [userId]);

  const fetchProfile = async () => {
    try {
      const res = await authFetch(`${API.users}/users/${userId}`);
      if (res.ok) {
        const data = await res.json();
        setProfile(data);
        setBio(data.bio || '');
        setName(data.name || '');
        setFollowing(data.followers?.includes(user?.user_id));
      }
    } catch {}
    setLoading(false);
  };

  const fetchPosts = async () => {
    try {
      const res = await authFetch(`${API.posts}/posts/user/${userId}`);
      if (res.ok) setPosts(await res.json());
    } catch {}
  };

  const handleFollow = async () => {
    const action = following ? 'unfollow' : 'follow';
    setFollowing(!following);
    try {
      await authFetch(`${API.users}/users/${userId}/${action}`, { method: 'POST' });
      fetchProfile();
    } catch {
      setFollowing(following);
    }
  };

  const handleSaveProfile = async () => {
    try {
      await authFetch(`${API.users}/users/me`, {
        method: 'PUT',
        body: JSON.stringify({ name, bio })
      });
      setProfile(prev => ({ ...prev, name, bio }));
      setEditMode(false);
    } catch {}
  };

  const initials = profile?.name?.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2) || '?';

  if (loading) return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <div className="page-container" style={{ textAlign: 'center', paddingTop: 80 }}>
          <div className="spinner" style={{ margin: '0 auto' }} />
        </div>
      </main>
    </div>
  );

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <div className="page-container">
          <div className="profile-header">
            <div className="profile-cover" />
            <div className="profile-avatar-wrap">
              <div className="profile-avatar">{initials}</div>
            </div>

            {editMode ? (
              <>
                <div className="form-group">
                  <label className="form-label">Name</label>
                  <input className="form-input" value={name} onChange={e => setName(e.target.value)} />
                </div>
                <div className="form-group">
                  <label className="form-label">Bio</label>
                  <textarea className="form-input" value={bio} onChange={e => setBio(e.target.value)} rows={3} />
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  <button className="btn btn-primary btn-sm" onClick={handleSaveProfile}>Save</button>
                  <button className="btn btn-secondary btn-sm" onClick={() => setEditMode(false)}>Cancel</button>
                </div>
              </>
            ) : (
              <>
                <div className="profile-name">{profile?.name}</div>
                <div className="profile-bio">{profile?.bio || 'No bio yet.'}</div>

                <div className="profile-stats">
                  <div className="stat-item">
                    <div className="stat-number">{posts.length}</div>
                    <div className="stat-label">Posts</div>
                  </div>
                  <div className="stat-item">
                    <div className="stat-number">{profile?.followers?.length || 0}</div>
                    <div className="stat-label">Followers</div>
                  </div>
                  <div className="stat-item">
                    <div className="stat-number">{profile?.following?.length || 0}</div>
                    <div className="stat-label">Following</div>
                  </div>
                </div>

                <div style={{ marginTop: 20 }}>
                  {isOwn
                    ? <button className="btn btn-secondary btn-sm" onClick={() => setEditMode(true)}>Edit Profile</button>
                    : <button className={`btn btn-sm ${following ? 'btn-secondary' : 'btn-primary'}`} onClick={handleFollow}>
                        {following ? 'Unfollow' : 'Follow'}
                      </button>}
                </div>
              </>
            )}
          </div>

          <h2 style={{ marginBottom: 16, fontSize: 18 }}>Posts</h2>

          {posts.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">✍️</div>
              <h3>No posts yet</h3>
              <p>{isOwn ? 'Share your first post!' : 'This user hasn\'t posted yet.'}</p>
            </div>
          ) : (
            posts.map(post => (
              <PostCard
                key={post._id || post.post_id}
                post={post}
                authorData={profile}
                onDelete={id => setPosts(prev => prev.filter(p => (p._id || p.post_id) !== id))}
              />
            ))
          )}
        </div>
      </main>
    </div>
  );
}
