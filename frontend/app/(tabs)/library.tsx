import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  TextInput,
} from 'react-native';
import { Colors, Typography } from '../../constants/Theme';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from '../../contexts/AuthContext';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Resource {
  id: string;
  type: string;
  title: string;
  arabic_text?: string;
  transliteration?: string;
  translation: string;
  context?: string;
  reference?: string;
  prompt?: string;
  tags: string[];
  theme?: string;
}

export default function Library() {
  const [resources, setResources] = useState<Resource[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string | null>('ayah');  // Default to Ayahs
  const [search, setSearch] = useState('');
  const { token } = useAuth();

  useEffect(() => {
    loadResources();
  }, [filter, search]);

  const loadResources = async () => {
    setLoading(true);
    try {
      let url = `${API_URL}/api/library/resources?`;
      if (filter) url += `type=${filter}&`;
      if (search) url += `search=${search}`;

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      const data = await response.json();
      setResources(data);
    } catch (error) {
      console.error('Error loading resources:', error);
    } finally {
      setLoading(false);
    }
  };

  const renderResource = ({ item }: { item: Resource }) => (
    <View style={styles.card}>
      <View style={styles.cardHeader}>
        <View style={[styles.badge, { backgroundColor: getTypeColor(item.type) }]}>
          <Text style={styles.badgeText}>{item.type.toUpperCase()}</Text>
        </View>
      </View>
      
      <Text style={styles.cardTitle}>{item.title}</Text>
      
      {item.arabic_text && (
        <Text style={styles.arabicText}>{item.arabic_text}</Text>
      )}
      
      {item.transliteration && (
        <Text style={styles.transliteration}>{item.transliteration}</Text>
      )}
      
      <Text style={styles.translation}>{item.translation}</Text>
      
      {item.reference && (
        <Text style={styles.reference}>{item.reference}</Text>
      )}
      
      {item.prompt && (
        <View style={styles.promptContainer}>
          <Text style={styles.promptLabel}>Reflect:</Text>
          <Text style={styles.promptText}>{item.prompt}</Text>
        </View>
      )}
      
      <View style={styles.tags}>
        {item.tags.slice(0, 3).map((tag, index) => (
          <View key={index} style={styles.tag}>
            <Text style={styles.tagText}>{tag}</Text>
          </View>
        ))}
      </View>
    </View>
  );

  const getTypeColor = (type: string) => {
    switch (type) {
      case "ayah": return Colors.accent;
      case 'hadith': return Colors.cardBg;
      case 'story': return Colors.cardBg;
      case 'dua': return Colors.accent;
      default: return Colors.subtle;
    }
  };

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      <View style={styles.searchContainer}>
        <Ionicons name="search" size={20} color={Colors.tertiary} style={styles.searchIcon} />
        <TextInput
          style={styles.searchInput}
          placeholder="Search resources..."
          value={search}
          onChangeText={setSearch}
        />
      </View>

      <View style={styles.filterContainer}>
        <TouchableOpacity
          style={[styles.filterButton, filter === 'ayah' && styles.filterButtonActive]}
          onPress={() => setFilter('ayah')}
        >
          <Text style={[styles.filterText, filter === 'ayah' && styles.filterTextActive]}>Ayahs</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.filterButton, filter === 'hadith' && styles.filterButtonActive]}
          onPress={() => setFilter('hadith')}
        >
          <Text style={[styles.filterText, filter === 'hadith' && styles.filterTextActive]}>Hadith</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.filterButton, filter === 'story' && styles.filterButtonActive]}
          onPress={() => setFilter('story')}
        >
          <Text style={[styles.filterText, filter === 'story' && styles.filterTextActive]}>Stories</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.filterButton, filter === 'dua' && styles.filterButtonActive]}
          onPress={() => setFilter('dua')}
        >
          <Text style={[styles.filterText, filter === 'dua' && styles.filterTextActive]}>Duas</Text>
        </TouchableOpacity>
      </View>

      {loading ? (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color={Colors.primary} />
        </View>
      ) : resources.length === 0 ? (
        <View style={styles.emptyContainer}>
          <Ionicons name="book-outline" size={64} color={Colors.subtle} />
          <Text style={styles.emptyText}>No resources found</Text>
          <Text style={styles.emptySubtext}>Try a different search or filter</Text>
        </View>
      ) : (
        <FlatList
          data={resources}
          renderItem={renderResource}
          keyExtractor={item => item.id}
          contentContainerStyle={styles.list}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'white',
    margin: 16,
    paddingHorizontal: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: Colors.subtle,
  },
  searchIcon: {
    marginRight: 8,
  },
  searchInput: {
    flex: 1,
    paddingVertical: 12,
    fontSize: 16,
  },
  filterContainer: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    gap: 8,
    marginBottom: 16,
  },
  filterButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: 'white',
    borderWidth: 1,
    borderColor: Colors.subtle,
  },
  filterButtonActive: {
    backgroundColor: Colors.accent,
    backgroundColor: Colors.accent,
    backgroundColor: Colors.accent,
    borderColor: Colors.accent,
  },
  filterText: {
    fontSize: 14,
    color: Colors.secondary,
    fontWeight: '500',
  },
  filterTextActive: {
    color: 'white',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 32,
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
    marginTop: 4,
  },
  list: {
    padding: 16,
  },
  card: {
    backgroundColor: 'white',
    borderRadius: 16,
    padding: 16,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  cardHeader: {
    marginBottom: 12,
  },
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  badgeText: {
    fontSize: 11,
    fontWeight: '700',
    color: 'white',
  },
  cardTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: Colors.primary,
    marginBottom: 12,
  },
  arabicText: {
    fontSize: 24,
    textAlign: 'right',
    color: Colors.primary,
    marginBottom: 8,
    lineHeight: 36,
  },
  transliteration: {
    fontSize: 14,
    fontStyle: 'italic',
    color: Colors.secondary,
    marginBottom: 8,
  },
  translation: {
    fontSize: 16,
    color: 'Colors.secondary',
    lineHeight: 24,
    marginBottom: 8,
  },
  reference: {
    fontSize: 14,
    color: Colors.tertiary,
    fontWeight: '500',
    marginBottom: 12,
  },
  promptContainer: {
    backgroundColor: '#F8F9FA',
    padding: 12,
    borderRadius: 8,
    marginBottom: 12,
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
  },
  promptLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: Colors.secondary,
    marginBottom: 4,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  promptText: {
    fontSize: 14,
    color: 'Colors.secondary',
    lineHeight: 20,
    fontStyle: 'italic',
  },
  tags: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  tag: {
    backgroundColor: '#F3F4F6',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 8,
  },
  tagText: {
    fontSize: 12,
    color: Colors.secondary,
  },
});
