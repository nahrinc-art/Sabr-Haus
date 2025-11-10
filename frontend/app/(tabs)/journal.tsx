import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Image,
  Alert,
  Modal,
} from 'react-native';
import { Colors, Typography } from '../../constants/Theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../contexts/AuthContext';
import Constants from 'expo-constants';
import * as ImagePicker from 'expo-image-picker';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

const MOOD_EMOJIS = ['😊', '😌', '😔', '😰', '🥰', '😤', '🙏', '💭'];
const PRIVACY_OPTIONS = [
  { value: 'private', label: 'Private', icon: 'lock-closed' },
  { value: 'friends', label: 'Friends', icon: 'people' },
  { value: 'public', label: 'Public', icon: 'globe' },
];

export default function JournalEnhanced() {
  const { token } = useAuth();
  const [content, setContent] = useState('');
  const [selectedMood, setSelectedMood] = useState('');
  const [privacy, setPrivacy] = useState('private');
  const [photos, setPhotos] = useState<string[]>([]);
  const [quote, setQuote] = useState('');
  const [entries, setEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [showMoodStats, setShowMoodStats] = useState(false);
  const [moodStats, setMoodStats] = useState<any>(null);

  useEffect(() => {
    if (token) {
      loadEntries();
      loadMoodStats();
    }
  }, [token]);

  const loadEntries = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/journal/entries`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.ok) {
        const data = await response.json();
        setEntries(data);
      }
    } catch (error) {
      console.error('Failed to load entries:', error);
    }
  };

  const loadMoodStats = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/journal/mood-stats`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.ok) {
        const data = await response.json();
        setMoodStats(data);
      }
    } catch (error) {
      console.error('Failed to load mood stats:', error);
    }
  };

  const pickImage = async () => {
    // Limit to 5 photos per entry
    if (photos.length >= 5) {
      Alert.alert('Photo Limit', 'You can add up to 5 photos per journal entry');
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      aspect: [4, 3],
      quality: 0.5,
      base64: true,
    });

    if (!result.canceled && result.assets[0].base64) {
      setPhotos([...photos, `data:image/jpeg;base64,${result.assets[0].base64}`]);
    }
  };

  const createEntry = async () => {
    // Allow saving with just mood, photos, or quote - text is optional
    if (!content.trim() && !selectedMood && photos.length === 0 && !quote.trim()) {
      Alert.alert('Error', 'Please add at least a mood, photo, quote, or text');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${BACKEND_URL}/api/journal/entries`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          content,
          mood: selectedMood,
          photos,
          quotes: quote ? [quote] : [],
          spiritual_tags: [],
          privacy,
        }),
      });

      if (response.ok) {
        Alert.alert('Success', 'Journal entry created!');
        setContent('');
        setSelectedMood('');
        setPhotos([]);
        setQuote('');
        setPrivacy('private');
        await loadEntries();
        await loadMoodStats();
      } else {
        Alert.alert('Error', 'Failed to create entry');
      }
    } catch (error) {
      console.error('Failed to create entry:', error);
      Alert.alert('Error', 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  const deleteEntry = async (entryId: string) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/journal/entries/${entryId}`, {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        await loadEntries();
        await loadMoodStats();
      } else {
        console.error('Failed to delete entry');
      }
    } catch (error) {
      console.error('Failed to delete entry:', error);
    }
  };

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      <ScrollView contentContainerStyle={styles.content}>
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="book" size={32} color={Colors.primary} />
          <Text style={styles.headerTitle}>My Journal</Text>
          <TouchableOpacity onPress={() => setShowMoodStats(true)}>
            <Ionicons name="stats-chart" size={24} color={Colors.secondary} />
          </TouchableOpacity>
        </View>

        {/* Mood Selector */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>How are you feeling?</Text>
          <View style={styles.moodGrid}>
            {MOOD_EMOJIS.map((emoji, index) => (
              <TouchableOpacity
                key={index}
                style={[
                  styles.moodButton,
                  selectedMood === emoji && styles.moodButtonSelected,
                ]}
                onPress={() => setSelectedMood(emoji)}
              >
                <Text style={styles.moodEmoji}>{emoji}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Text Entry */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>What's on your mind?</Text>
          <TextInput
            style={styles.textInput}
            placeholder="Write your thoughts..."
            value={content}
            onChangeText={setContent}
            multiline
            numberOfLines={6}
          />
        </View>

        {/* Quote */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Add a Quote (Optional)</Text>
          <TextInput
            style={styles.quoteInput}
            placeholder="A meaningful quote or verse..."
            value={quote}
            onChangeText={setQuote}
          />
        </View>

        {/* Photos */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>Photos ({photos.length}/5)</Text>
            <TouchableOpacity 
              style={[styles.addPhotoButton, photos.length >= 5 && styles.addPhotoButtonDisabled]} 
              onPress={pickImage}
              disabled={photos.length >= 5}
            >
              <Ionicons name="camera" size={20} color="white" />
              <Text style={styles.addPhotoText}>Add Photo</Text>
            </TouchableOpacity>
          </View>
          {photos.length > 0 && (
            <View style={styles.photoGrid}>
              {photos.map((photo, index) => (
                <View key={index} style={styles.photoContainer}>
                  <Image source={{ uri: photo }} style={styles.photo} />
                  <TouchableOpacity
                    style={styles.removePhotoButton}
                    onPress={() => setPhotos(photos.filter((_, i) => i !== index))}
                  >
                    <Ionicons name="close-circle" size={24} color="#DC2626" />
                  </TouchableOpacity>
                </View>
              ))}
            </View>
          )}
        </View>

        {/* Privacy */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Who can see this?</Text>
          <View style={styles.privacyGrid}>
            {PRIVACY_OPTIONS.map((option) => (
              <TouchableOpacity
                key={option.value}
                style={[
                  styles.privacyButton,
                  privacy === option.value && styles.privacyButtonSelected,
                ]}
                onPress={() => setPrivacy(option.value)}
              >
                <Ionicons
                  name={option.icon as any}
                  size={20}
                  color={privacy === option.value ? Colors.accent : Colors.secondary}
                />
                <Text
                  style={[
                    styles.privacyLabel,
                    privacy === option.value && styles.privacyLabelSelected,
                  ]}
                >
                  {option.label}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Save Button */}
        <TouchableOpacity
          style={styles.saveButton}
          onPress={createEntry}
          disabled={loading}
        >
          <Ionicons name="checkmark-circle" size={24} color="white" />
          <Text style={styles.saveButtonText}>
            {loading ? 'Saving...' : 'Save Entry'}
          </Text>
        </TouchableOpacity>

        {/* Feed - Instagram Style */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Your Journal</Text>
          {entries.length === 0 ? (
            <View style={styles.emptyFeed}>
              <Ionicons name="book-outline" size={64} color={Colors.subtle} />
              <Text style={styles.emptyText}>No entries yet</Text>
              <Text style={styles.emptySubtext}>Create your first memory above</Text>
            </View>
          ) : (
            entries.map((entry) => (
              <View key={entry.id} style={styles.feedCard}>
                {/* Header with mood, date, privacy, and delete */}
                <View style={styles.feedHeader}>
                  <View style={styles.feedHeaderLeft}>
                    {entry.mood && <Text style={styles.feedMood}>{entry.mood}</Text>}
                    <Text style={styles.feedDate}>
                      {new Date(entry.created_at).toLocaleDateString('en-US', {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric'
                      })}
                    </Text>
                  </View>
                  <View style={{flexDirection: 'row', alignItems: 'center', gap: 8}}>
                    <View style={styles.privacyBadge}>
                      <Ionicons 
                        name={
                          entry.privacy === 'private' ? 'lock-closed' :
                          entry.privacy === 'friends' ? 'people' : 'globe'
                        } 
                        size={12} 
                        color={Colors.secondary} 
                      />
                      <Text style={styles.privacyText}>
                        {entry.privacy === 'private' ? 'Private' :
                         entry.privacy === 'friends' ? 'Friends' : 'Public'}
                      </Text>
                    </View>
                    <TouchableOpacity
                      onPress={() => deleteEntry(entry.id)}
                      style={{padding: 4}}
                    >
                      <Ionicons name="trash-outline" size={18} color="#DC2626" />
                    </TouchableOpacity>
                  </View>
                </View>

                {/* Photos */}
                {entry.photos && entry.photos.length > 0 && (
                  <View style={styles.photosSection}>
                    {entry.photos.map((photo: string, index: number) => (
                      <Image 
                        key={`photo-${entry.id}-${index}`}
                        source={{ uri: photo }} 
                        style={styles.feedPhotoImage}
                        resizeMode="contain"
                      />
                    ))}
                  </View>
                )}

                {/* Quote */}
                {entry.quotes && entry.quotes.length > 0 && (
                  <View style={styles.feedQuote}>
                    <Ionicons name="quote" size={16} color={Colors.primary} />
                    <Text style={styles.feedQuoteText}>"{entry.quotes[0]}"</Text>
                  </View>
                )}

                {/* Content */}
                {entry.content && (
                  <Text style={styles.feedContent}>{entry.content}</Text>
                )}
              </View>
            ))
          )}
        </View>
      </ScrollView>

      {/* Mood Stats Modal */}
      <Modal visible={showMoodStats} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Mood Statistics</Text>
              <TouchableOpacity onPress={() => setShowMoodStats(false)}>
                <Ionicons name="close" size={28} color={Colors.primary} />
              </TouchableOpacity>
            </View>
            {moodStats && (
              <View>
                <Text style={styles.statsText}>
                  Total Entries: {moodStats.total_entries}
                </Text>
                <Text style={styles.statsSubtitle}>Mood Distribution:</Text>
                {Object.entries(moodStats.mood_counts).map(([mood, count]: [string, any]) => (
                  <View key={mood} style={styles.moodStatRow}>
                    <Text style={styles.moodStatEmoji}>{mood}</Text>
                    <Text style={styles.moodStatCount}>{count} times</Text>
                  </View>
                ))}
              </View>
            )}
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
  content: {
    padding: 16,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 24,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: '600',
    color: Colors.primary,
    fontFamily: Typography.heading,
  },
  section: {
    marginBottom: 24,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
    marginBottom: 12,
  },
  moodGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  moodButton: {
    width: 60,
    height: 60,
    borderRadius: 30,
    backgroundColor: 'white',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#F3F4F6',
  },
  moodButtonSelected: {
    borderColor: Colors.primary,
    backgroundColor: '#F0F9F4',
  },
  moodEmoji: {
    fontSize: 32,
  },
  textInput: {
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    fontSize: 16,
    color: Colors.primary,
    borderWidth: 1,
    borderColor: '#F3F4F6',
    minHeight: 120,
    textAlignVertical: 'top',
  },
  quoteInput: {
    backgroundColor: Colors.cardBg,
    borderRadius: 12,
    padding: 12,
    fontSize: 14,
    fontStyle: 'italic',
    color: Colors.secondary,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  addPhotoButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.accent,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    gap: 4,
  },
  addPhotoButtonDisabled: {
    backgroundColor: Colors.subtle,
    opacity: 0.6,
  },
  addPhotoText: {
    color: 'white',
    fontSize: 14,
    fontWeight: '600',
  },
  photoGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  photoContainer: {
    position: 'relative',
  },
  photo: {
    width: 100,
    height: 100,
    borderRadius: 8,
  },
  removePhotoButton: {
    position: 'absolute',
    top: -8,
    right: -8,
    backgroundColor: 'white',
    borderRadius: 12,
  },
  privacyGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  privacyButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'white',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#F3F4F6',
    gap: 8,
  },
  privacyButtonSelected: {
    borderColor: Colors.accent,
    backgroundColor: Colors.background,
  },
  privacyLabel: {
    fontSize: 14,
    color: Colors.secondary,
  },
  privacyLabelSelected: {
    color: Colors.accent,
    fontWeight: '600',
  },
  saveButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.accent,
    paddingVertical: 16,
    borderRadius: 12,
    marginBottom: 24,
    gap: 8,
  },
  saveButtonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: '600',
  },
  emptyFeed: {
    alignItems: 'center',
    paddingVertical: 48,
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
  feedCard: {
    backgroundColor: 'white',
    borderRadius: 16,
    marginBottom: 16,
    overflow: 'hidden',
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  feedHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  feedHeaderLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  feedMood: {
    fontSize: 28,
  },
  feedDate: {
    fontSize: 13,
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
  },
  privacyText: {
    fontSize: 11,
    color: Colors.secondary,
    fontWeight: '600',
  },
  photoGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  feedPhoto: {
    backgroundColor: '#F3F4F6',
  },
  feedPhotoSingle: {
    width: '100%',
    height: 250,
    resizeMode: 'cover',
  },
  feedPhotoDouble: {
    width: '50%',
    height: 180,
    resizeMode: 'cover',
  },
  feedPhotoMulti: {
    width: '50%',
    height: 150,
    resizeMode: 'cover',
  },
  morePhotosOverlay: {
    position: 'absolute',
    bottom: 0,
    right: 0,
    width: '50%',
    height: 200,
    backgroundColor: 'rgba(0, 0, 0, 0.6)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  morePhotosText: {
    color: 'white',
    fontSize: 32,
    fontWeight: 'bold',
  },
  feedQuote: {
    flexDirection: 'row',
    gap: 8,
    padding: 16,
    backgroundColor: '#F0F9F4',
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
  },
  feedQuoteText: {
    flex: 1,
    fontSize: 15,
    fontStyle: 'italic',
    color: 'Colors.secondary',
    lineHeight: 22,
  },
  feedContent: {
    fontSize: 15,
    color: Colors.primary,
    lineHeight: 24,
    padding: 16,
  },
  photoContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 4,
    padding: 4,
  },
  photoWrapper: {
    width: '32%',
    height: 100,
    backgroundColor: '#F3F4F6',
    borderRadius: 8,
    overflow: 'hidden',
    justifyContent: 'center',
    alignItems: 'center',
  },
  photoImage: {
    width: '100%',
    height: '100%',
    resizeMode: 'cover',
  },
  photosSection: {
    width: '100%',
    backgroundColor: Colors.cardBg,
  },
  feedPhotoImage: {
    width: '100%',
    height: 200,
    resizeMode: 'contain',
    backgroundColor: '#F3F4F6',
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
    maxHeight: '70%',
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
  statsText: {
    fontSize: 16,
    color: Colors.primary,
    marginBottom: 16,
  },
  statsSubtitle: {
    fontSize: 14,
    fontWeight: '600',
    color: Colors.secondary,
    marginBottom: 12,
  },
  moodStatRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  moodStatEmoji: {
    fontSize: 24,
  },
  moodStatCount: {
    fontSize: 14,
    color: Colors.secondary,
  },
});
