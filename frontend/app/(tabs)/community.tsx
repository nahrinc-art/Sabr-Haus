import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Image,
  RefreshControl,
} from 'react-native';
import { Colors, Typography } from '../../constants/Theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../contexts/AuthContext';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

export default function Community() {
  const { token } = useAuth();
  const [activeTab, setActiveTab] = useState<'friends' | 'discover'>('friends');
  const [feed, setFeed] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadFeed();
  }, [activeTab]);

  const loadFeed = async () => {
    setLoading(true);
    try {
      const endpoint = activeTab === 'friends' 
        ? `${BACKEND_URL}/api/feed/friends`
        : `${BACKEND_URL}/api/feed/discover`;
      
      const response = await fetch(endpoint, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.ok) {
        const data = await response.json();
        setFeed(data);
      }
    } catch (error) {
      console.error('Failed to load feed:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const toggleLike = async (postId: string, isLiked: boolean) => {
    try {
      const method = isLiked ? 'DELETE' : 'POST';
      const response = await fetch(`${BACKEND_URL}/api/posts/${postId}/like?post_type=journal`, {
        method,
        headers: { Authorization: `Bearer ${token}` },
      });

      if (response.ok) {
        // Update local state
        setFeed(feed.map(post => {
          if (post.id === postId) {
            return {
              ...post,
              liked_by_me: !isLiked,
              likes_count: isLiked ? post.likes_count - 1 : post.likes_count + 1
            };
          }
          return post;
        }));
      }
    } catch (error) {
      console.error('Failed to toggle like:', error);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadFeed();
  };

  const renderPost = (post: any) => (
    <View key={post.id} style={styles.postCard}>
      {/* User Header */}
      <View style={styles.postHeader}>
        <View style={styles.userInfo}>
          {post.user.profile_picture ? (
            <Image source={{ uri: post.user.profile_picture }} style={styles.avatar} />
          ) : (
            <View style={[styles.avatar, styles.avatarPlaceholder]}>
              <Text style={styles.avatarText}>{post.user.name[0].toUpperCase()}</Text>
            </View>
          )}
          <View>
            <Text style={styles.userName}>{post.user.name}</Text>
            <Text style={styles.postTime}>
              {new Date(post.created_at).toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric',
                hour: 'numeric',
                minute: '2-digit'
              })}
            </Text>
          </View>
        </View>
        {post.mood && <Text style={styles.moodEmoji}>{post.mood}</Text>}
      </View>

      {/* Photos */}
      {post.photos && post.photos.length > 0 && (
        <View style={styles.photosSection}>
          {post.photos.map((photo: string, index: number) => (
            <Image 
              key={`photo-${post.id}-${index}`}
              source={{ uri: photo }} 
              style={styles.postPhoto}
              resizeMode="contain"
            />
          ))}
        </View>
      )}

      {/* Quote */}
      {post.quotes && post.quotes.length > 0 && (
        <View style={styles.quoteSection}>
          <Ionicons name="quote" size={16} color={Colors.primary} />
          <Text style={styles.quoteText}>"{post.quotes[0]}"</Text>
        </View>
      )}

      {/* Content */}
      {post.content && (
        <Text style={styles.postContent}>{post.content}</Text>
      )}

      {/* Actions */}
      <View style={styles.actions}>
        <TouchableOpacity 
          style={styles.actionButton}
          onPress={() => toggleLike(post.id, post.liked_by_me)}
        >
          <Ionicons 
            name={post.liked_by_me ? "heart" : "heart-outline"} 
            size={24} 
            color={post.liked_by_me ? "#DC2626" : Colors.secondary} 
          />
          <Text style={styles.actionText}>{post.likes_count || 0}</Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.actionButton}>
          <Ionicons name="chatbubble-outline" size={24} color={Colors.secondary} />
          <Text style={styles.actionText}>{post.comments_count || 0}</Text>
        </TouchableOpacity>

        <View style={styles.privacyBadge}>
          <Ionicons 
            name={post.privacy === 'private' ? 'lock-closed' : post.privacy === 'friends' ? 'people' : 'globe'} 
            size={12} 
            color={Colors.secondary} 
          />
          <Text style={styles.privacyText}>
            {post.privacy === 'private' ? 'Private' : post.privacy === 'friends' ? 'Friends' : 'Public'}
          </Text>
        </View>
      </View>
    </View>
  );

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Community</Text>
      </View>

      {/* Toggle Tabs */}
      <View style={styles.tabContainer}>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'friends' && styles.activeTab]}
          onPress={() => setActiveTab('friends')}
        >
          <Ionicons 
            name="people" 
            size={20} 
            color={activeTab === 'friends' ? Colors.accent : Colors.secondary} 
          />
          <Text style={[styles.tabText, activeTab === 'friends' && styles.activeTabText]}>
            Friends
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.tab, activeTab === 'discover' && styles.activeTab]}
          onPress={() => setActiveTab('discover')}
        >
          <Ionicons 
            name="compass" 
            size={20} 
            color={activeTab === 'discover' ? Colors.accent : Colors.secondary} 
          />
          <Text style={[styles.tabText, activeTab === 'discover' && styles.activeTabText]}>
            Discover
          </Text>
        </TouchableOpacity>
      </View>

      {/* Feed */}
      <ScrollView
        style={styles.feed}
        contentContainerStyle={styles.feedContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
      >
        {loading && feed.length === 0 ? (
          <View style={styles.emptyState}>
            <Text style={styles.emptyText}>Loading...</Text>
          </View>
        ) : feed.length === 0 ? (
          <View style={styles.emptyState}>
            <Ionicons 
              name={activeTab === 'friends' ? "people-outline" : "compass-outline"} 
              size={64} 
              color={Colors.subtle} 
            />
            <Text style={styles.emptyTitle}>
              {activeTab === 'friends' ? 'No posts from friends yet' : 'No public posts yet'}
            </Text>
            <Text style={styles.emptySubtext}>
              {activeTab === 'friends' 
                ? 'Add friends to see their reflections here' 
                : 'Be the first to share a public reflection'}
            </Text>
          </View>
        ) : (
          feed.map(post => renderPost(post))
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  header: {
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
    backgroundColor: 'white',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: '600',
    color: Colors.primary,
  },
  tabContainer: {
    flexDirection: 'row',
    backgroundColor: 'white',
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  tab: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
    gap: 8,
    borderBottomWidth: 2,
    borderBottomColor: 'transparent',
  },
  activeTab: {
    borderBottomColor: Colors.accent,
  },
  tabText: {
    fontSize: 16,
    fontWeight: '500',
    color: Colors.secondary,
  },
  activeTabText: {
    color: Colors.accent,
    fontWeight: '600',
  },
  feed: {
    flex: 1,
  },
  feedContent: {
    padding: 16,
  },
  postCard: {
    backgroundColor: 'white',
    borderRadius: 12,
    marginBottom: 16,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  postHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 12,
  },
  userInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: 20,
  },
  avatarPlaceholder: {
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  avatarText: {
    color: 'white',
    fontSize: 18,
    fontWeight: '600',
  },
  userName: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
  },
  postTime: {
    fontSize: 12,
    color: Colors.tertiary,
  },
  moodEmoji: {
    fontSize: 28,
  },
  photosSection: {
    width: '100%',
    backgroundColor: Colors.cardBg,
  },
  postPhoto: {
    width: '100%',
    height: 200,
    backgroundColor: '#F3F4F6',
  },
  quoteSection: {
    flexDirection: 'row',
    gap: 8,
    padding: 16,
    backgroundColor: '#F0F9F4',
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
  },
  quoteText: {
    flex: 1,
    fontSize: 15,
    fontStyle: 'italic',
    color: 'Colors.secondary',
    lineHeight: 22,
  },
  postContent: {
    fontSize: 15,
    color: Colors.primary,
    lineHeight: 24,
    padding: 16,
  },
  actions: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 12,
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
    gap: 24,
  },
  actionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  actionText: {
    fontSize: 14,
    color: Colors.secondary,
    fontWeight: '500',
  },
  privacyBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.cardBg,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
    gap: 4,
    marginLeft: 'auto',
  },
  privacyText: {
    fontSize: 11,
    color: Colors.secondary,
    fontWeight: '600',
  },
  emptyState: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 64,
    paddingHorizontal: 32,
  },
  emptyTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: Colors.secondary,
    marginTop: 16,
    textAlign: 'center',
  },
  emptyText: {
    fontSize: 16,
    color: Colors.tertiary,
  },
  emptySubtext: {
    fontSize: 14,
    color: Colors.tertiary,
    marginTop: 8,
    textAlign: 'center',
  },
});
