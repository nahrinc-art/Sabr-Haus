import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Image,
  RefreshControl,
  Alert,
  Modal,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { Colors } from '../../constants/Theme';
import { useAuth } from '../../contexts/AuthContext';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

const CATEGORIES = [
  { value: 'faith', label: 'Faith', icon: 'book', color: Colors.primary },
  { value: 'daily_life', label: 'Daily Life', icon: 'home', color: '#B8D4E8' },
  { value: 'learning', label: 'Learning', icon: 'school', color: '#E8D4A8' },
  { value: 'events', label: 'Events', icon: 'calendar', color: '#E8A8B8' },
  { value: 'inspiration', label: 'Inspiration', icon: 'sparkles', color: '#D4A8E8' },
];

export default function Social() {
  const { token } = useAuth();
  const [posts, setPosts] = useState<any[]>([]);
  const [refreshing, setRefreshing] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newPostContent, setNewPostContent] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('faith');
  const [filterCategory, setFilterCategory] = useState('');
  const [showCommentsModal, setShowCommentsModal] = useState(false);
  const [selectedPost, setSelectedPost] = useState<any>(null);
  const [comments, setComments] = useState<any[]>([]);
  const [newComment, setNewComment] = useState('');

  useEffect(() => {
    loadPosts();
  }, [filterCategory]);

  const loadPosts = async () => {
    try {
      const url = filterCategory
        ? `${BACKEND_URL}/api/social/posts?category=${filterCategory}`
        : `${BACKEND_URL}/api/social/posts`;
      
      const response = await fetch(url);
      if (response.ok) {
        const data = await response.json();
        setPosts(data);
      }
    } catch (error) {
      console.error('Failed to load posts:', error);
    }
  };

  const createPost = async () => {
    if (!newPostContent.trim()) {
      Alert.alert('Error', 'Please write something');
      return;
    }

    try {
      const response = await fetch(`${BACKEND_URL}/api/social/posts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          content: newPostContent,
          category: selectedCategory,
          photos: [],
          quotes: [],
        }),
      });

      if (response.ok) {
        setNewPostContent('');
        setShowCreateModal(false);
        await loadPosts();
        Alert.alert('Success', 'Post created!');
      } else {
        Alert.alert('Error', 'Failed to create post');
      }
    } catch (error) {
      console.error('Failed to create post:', error);
      Alert.alert('Error', 'Something went wrong');
    }
  };

  const likePost = async (postId: string) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/social/posts/${postId}/like`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        // Update local state
        setPosts(posts.map(post => {
          if (post.id === postId) {
            return {
              ...post,
              likes_count: data.liked ? post.likes_count + 1 : post.likes_count - 1,
            };
          }
          return post;
        }));
      }
    } catch (error) {
      console.error('Failed to like post:', error);
    }
  };

  const loadComments = async (postId: string) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/social/posts/${postId}/comments`);
      if (response.ok) {
        const data = await response.json();
        setComments(data);
      }
    } catch (error) {
      console.error('Failed to load comments:', error);
    }
  };

  const addComment = async () => {
    if (!newComment.trim() || !selectedPost) return;

    try {
      const response = await fetch(
        `${BACKEND_URL}/api/social/posts/${selectedPost.id}/comments`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ content: newComment }),
        }
      );

      if (response.ok) {
        setNewComment('');
        await loadComments(selectedPost.id);
        // Update comments count
        setPosts(posts.map(post =>
          post.id === selectedPost.id
            ? { ...post, comments_count: post.comments_count + 1 }
            : post
        ));
      }
    } catch (error) {
      console.error('Failed to add comment:', error);
    }
  };

  const openComments = (post: any) => {
    setSelectedPost(post);
    loadComments(post.id);
    setShowCommentsModal(true);
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await loadPosts();
    setRefreshing(false);
  };

  const getCategoryInfo = (category: string) => {
    return CATEGORIES.find(c => c.value === category) || CATEGORIES[0];
  };

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Bubu Social</Text>
        <TouchableOpacity
          style={styles.createButton}
          onPress={() => setShowCreateModal(true)}
        >
          <Ionicons name="add-circle" size={32} color={Colors.primary} />
        </TouchableOpacity>
      </View>

      {/* Category Filter */}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.categoryScroll}>
        <TouchableOpacity
          style={[styles.categoryChip, !filterCategory && styles.categoryChipSelected]}
          onPress={() => setFilterCategory('')}
        >
          <Text style={[styles.categoryChipText, !filterCategory && styles.categoryChipTextSelected]}>
            All
          </Text>
        </TouchableOpacity>
        {CATEGORIES.map((cat) => (
          <TouchableOpacity
            key={cat.value}
            style={[
              styles.categoryChip,
              filterCategory === cat.value && styles.categoryChipSelected,
            ]}
            onPress={() => setFilterCategory(cat.value)}
          >
            <Ionicons name={cat.icon as any} size={16} color={filterCategory === cat.value ? '#059669' : Colors.secondary} />
            <Text style={[styles.categoryChipText, filterCategory === cat.value && styles.categoryChipTextSelected]}>
              {cat.label}
            </Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {/* Feed */}
      <ScrollView
        style={styles.feed}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        {posts.length === 0 ? (
          <View style={styles.emptyState}>
            <Ionicons name="earth" size={64} color={Colors.subtle} />
            <Text style={styles.emptyText}>No posts yet</Text>
            <Text style={styles.emptySubtext}>Be the first to share something!</Text>
          </View>
        ) : (
          posts.map((post) => {
            const categoryInfo = getCategoryInfo(post.category);
            return (
              <View key={post.id} style={styles.postCard}>
                <View style={styles.postHeader}>
                  <View style={styles.postAuthor}>
                    <View style={styles.avatar}>
                      <Ionicons name="person" size={20} color={Colors.secondary} />
                    </View>
                    <View>
                      <Text style={styles.username}>{post.username}</Text>
                      <View style={styles.categoryBadge} style={{backgroundColor: categoryInfo.color + '20'}}>
                        <Ionicons name={categoryInfo.icon as any} size={12} color={categoryInfo.color} />
                        <Text style={[styles.categoryBadgeText, {color: categoryInfo.color}]}>
                          {categoryInfo.label}
                        </Text>
                      </View>
                    </View>
                  </View>
                  <Text style={styles.postDate}>
                    {new Date(post.created_at).toLocaleDateString()}
                  </Text>
                </View>

                <Text style={styles.postContent}>{post.content}</Text>

                {post.quotes && post.quotes.length > 0 && (
                  <View style={styles.quoteBox}>
                    <Text style={styles.quoteText}>"{post.quotes[0]}"</Text>
                  </View>
                )}

                <View style={styles.postActions}>
                  <TouchableOpacity
                    style={styles.actionButton}
                    onPress={() => likePost(post.id)}
                  >
                    <Ionicons name="heart-outline" size={20} color="#DC2626" />
                    <Text style={styles.actionText}>{post.likes_count}</Text>
                  </TouchableOpacity>

                  <TouchableOpacity
                    style={styles.actionButton}
                    onPress={() => openComments(post)}
                  >
                    <Ionicons name="chatbubble-outline" size={20} color="#3B82F6" />
                    <Text style={styles.actionText}>{post.comments_count}</Text>
                  </TouchableOpacity>
                </View>
              </View>
            );
          })
        )}
      </ScrollView>

      {/* Create Post Modal */}
      <Modal visible={showCreateModal} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Create Post</Text>
              <TouchableOpacity onPress={() => setShowCreateModal(false)}>
                <Ionicons name="close" size={28} color={Colors.primary} />
              </TouchableOpacity>
            </View>

            <TextInput
              style={styles.postInput}
              placeholder="What's on your mind?"
              value={newPostContent}
              onChangeText={setNewPostContent}
              multiline
              numberOfLines={6}
            />

            <Text style={styles.modalLabel}>Category</Text>
            <View style={styles.categoryGrid}>
              {CATEGORIES.map((cat) => (
                <TouchableOpacity
                  key={cat.value}
                  style={[
                    styles.categoryOption,
                    selectedCategory === cat.value && styles.categoryOptionSelected,
                  ]}
                  onPress={() => setSelectedCategory(cat.value)}
                >
                  <Ionicons name={cat.icon as any} size={20} color={cat.color} />
                  <Text style={styles.categoryOptionText}>{cat.label}</Text>
                </TouchableOpacity>
              ))}
            </View>

            <TouchableOpacity style={styles.postButton} onPress={createPost}>
              <Text style={styles.postButtonText}>Post</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>

      {/* Comments Modal */}
      <Modal visible={showCommentsModal} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Comments</Text>
              <TouchableOpacity onPress={() => setShowCommentsModal(false)}>
                <Ionicons name="close" size={28} color={Colors.primary} />
              </TouchableOpacity>
            </View>

            <ScrollView style={styles.commentsList}>
              {comments.map((comment) => (
                <View key={comment.id} style={styles.commentCard}>
                  <Text style={styles.commentUsername}>{comment.username}</Text>
                  <Text style={styles.commentContent}>{comment.content}</Text>
                  <Text style={styles.commentDate}>
                    {new Date(comment.created_at).toLocaleString()}
                  </Text>
                </View>
              ))}
            </ScrollView>

            <View style={styles.commentInputContainer}>
              <TextInput
                style={styles.commentInput}
                placeholder="Write a comment..."
                value={newComment}
                onChangeText={setNewComment}
              />
              <TouchableOpacity style={styles.sendCommentButton} onPress={addComment}>
                <Ionicons name="send" size={20} color="white" />
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: '600',
    color: Colors.primary,
  },
  createButton: {
    padding: 4,
  },
  categoryScroll: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  categoryChip: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 8,
    marginRight: 8,
    borderRadius: 20,
    backgroundColor: 'white',
    borderWidth: 1,
    borderColor: '#F3F4F6',
    gap: 4,
  },
  categoryChipSelected: {
    backgroundColor: '#F0F9F4',
    borderColor: Colors.primary,
  },
  categoryChipText: {
    fontSize: 14,
    color: Colors.secondary,
  },
  categoryChipTextSelected: {
    color: '#059669',
    fontWeight: '600',
  },
  feed: {
    flex: 1,
  },
  emptyState: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 64,
  },
  emptyText: {
    fontSize: 18,
    fontWeight: '600',
    color: Colors.secondary,
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: Colors.tertiary,
    marginTop: 8,
  },
  postCard: {
    backgroundColor: 'white',
    marginHorizontal: 16,
    marginTop: 16,
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  postHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  postAuthor: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: '#F3F4F6',
    justifyContent: 'center',
    alignItems: 'center',
  },
  username: {
    fontSize: 14,
    fontWeight: '600',
    color: Colors.primary,
  },
  categoryBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 8,
    marginTop: 2,
    gap: 4,
  },
  categoryBadgeText: {
    fontSize: 10,
    fontWeight: '600',
  },
  postDate: {
    fontSize: 12,
    color: Colors.tertiary,
  },
  postContent: {
    fontSize: 15,
    color: '#4B5563',
    lineHeight: 22,
    marginBottom: 12,
  },
  quoteBox: {
    backgroundColor: Colors.cardBg,
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
    padding: 12,
    marginBottom: 12,
    borderRadius: 4,
  },
  quoteText: {
    fontSize: 14,
    fontStyle: 'italic',
    color: Colors.secondary,
  },
  postActions: {
    flexDirection: 'row',
    gap: 24,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
  },
  actionButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  actionText: {
    fontSize: 14,
    color: Colors.secondary,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: 'white',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 24,
    maxHeight: '90%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 24,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: Colors.primary,
  },
  postInput: {
    backgroundColor: Colors.cardBg,
    borderRadius: 12,
    padding: 16,
    fontSize: 16,
    color: Colors.primary,
    minHeight: 120,
    textAlignVertical: 'top',
    marginBottom: 16,
  },
  modalLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#4B5563',
    marginBottom: 12,
  },
  categoryGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
    marginBottom: 24,
  },
  categoryOption: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
    backgroundColor: Colors.cardBg,
    borderWidth: 2,
    borderColor: '#F3F4F6',
    gap: 8,
  },
  categoryOptionSelected: {
    borderColor: Colors.primary,
    backgroundColor: '#F0F9F4',
  },
  categoryOptionText: {
    fontSize: 14,
    color: '#4B5563',
  },
  postButton: {
    backgroundColor: Colors.primary,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  postButtonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: '600',
  },
  commentsList: {
    maxHeight: 400,
    marginBottom: 16,
  },
  commentCard: {
    backgroundColor: Colors.cardBg,
    borderRadius: 8,
    padding: 12,
    marginBottom: 8,
  },
  commentUsername: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.primary,
    marginBottom: 4,
  },
  commentContent: {
    fontSize: 14,
    color: '#4B5563',
    marginBottom: 4,
  },
  commentDate: {
    fontSize: 10,
    color: Colors.tertiary,
  },
  commentInputContainer: {
    flexDirection: 'row',
    gap: 8,
  },
  commentInput: {
    flex: 1,
    backgroundColor: Colors.cardBg,
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 10,
    fontSize: 14,
  },
  sendCommentButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
