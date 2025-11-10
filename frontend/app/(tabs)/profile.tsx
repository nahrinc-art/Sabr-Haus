import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Alert,
  Image,
  RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useAuth } from '../../contexts/AuthContext';
import { useFocusEffect } from '@react-navigation/native';
import Constants from 'expo-constants';
import { Colors, Typography } from '../../constants/Theme';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

export default function Profile() {
  const { user, logout, refreshUser, isLoading } = useAuth();
  const router = useRouter();
  const [refreshing, setRefreshing] = useState(false);

  useFocusEffect(
    React.useCallback(() => {
      refreshUser();
    }, [])
  );

  const onRefresh = async () => {
    setRefreshing(true);
    await refreshUser();
    setRefreshing(false);
  };

  const handleLogout = () => {
    Alert.alert(
      'Logout',
      'Are you sure you want to logout?',
      [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Logout', style: 'destructive', onPress: () => logout() },
      ]
    );
  };

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      <ScrollView 
        contentContainerStyle={styles.content}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        {/* Bismillah Header */}
        <View style={styles.bismillahContainer}>
          <Text style={styles.bismillahText}>بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ</Text>
          <Text style={styles.bismillahTranslation}>Bismillahir Rahmanir Rahim</Text>
          <Text style={styles.ayahQuote}>"Indeed, Allah is with the patient."</Text>
          <Text style={styles.ayahReference}>– Quran 2:153</Text>
        </View>

        <View style={styles.header}>
          {user?.profile_picture ? (
            <Image source={{ uri: user.profile_picture }} style={styles.avatarImage} />
          ) : (
            <View style={styles.avatarContainer}>
              <Ionicons name="person" size={48} color={Colors.white} />
            </View>
          )}
          <Text style={styles.name}>{user?.name}</Text>
          {user?.bio && (
            <Text style={styles.bio}>{user.bio}</Text>
          )}
        </View>

        <TouchableOpacity 
          style={styles.editProfileButton}
          onPress={() => router.push('/edit-profile')}
        >
          <Ionicons name="create-outline" size={20} color={Colors.primary} />
          <Text style={styles.editProfileText}>Edit Profile</Text>
        </TouchableOpacity>

        <View style={styles.quickActions}>
          <TouchableOpacity 
            style={styles.quickActionButton}
            onPress={() => router.push('/friends')}
          >
            <Ionicons name="people" size={24} color={Colors.primary} />
            <Text style={styles.quickActionText}>Friends</Text>
          </TouchableOpacity>
          
          <TouchableOpacity 
            style={styles.quickActionButton}
            onPress={() => router.push('/find-friends')}
          >
            <Ionicons name="person-add" size={24} color={Colors.primary} />
            <Text style={styles.quickActionText}>Find Friends</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>About Sabr Haus</Text>
          <View style={styles.card}>
            <Text style={styles.tagline}>Patience. Presence. Purpose.</Text>
            <Text style={styles.aboutText}>
              Your AI-Powered Sabr Coach and spiritual companion. Reflect, journal, and connect with a supportive community while exploring Quranic ayahs, Hadith, and inspiring stories to help you practice patience every day.
            </Text>
            <Text style={styles.aboutText}>
              Use modern technology to reconnect with the most essential part of yourself: your soul.
            </Text>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Important Note</Text>
          <View style={styles.noteCard}>
            <Ionicons name="information-circle" size={24} color={Colors.primary} />
            <Text style={styles.noteText}>
              Sabr Haus is a coach, not an advisor. We provide reflection questions and spiritual resources, but never give religious rulings, medical, legal, or financial advice.
            </Text>
          </View>
        </View>

        <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}>
          <Ionicons name="log-out-outline" size={20} color={Colors.white} />
          <Text style={styles.logoutText}>Logout</Text>
        </TouchableOpacity>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  content: {
    padding: 24,
  },
  bismillahContainer: {
    backgroundColor: Colors.cardBg,
    padding: 24,
    borderRadius: 16,
    alignItems: 'center',
    marginBottom: 24,
    borderWidth: 1,
    borderColor: Colors.accent,
  },
  bismillahText: {
    fontSize: Typography.xlarge,
    color: Colors.primary,
    marginBottom: 8,
    textAlign: 'center',
  },
  bismillahTranslation: {
    fontSize: Typography.regular,
    color: Colors.secondary,
    fontFamily: 'Lato-Regular',
    fontStyle: 'italic',
    marginBottom: 16,
    textAlign: 'center',
  },
  ayahQuote: {
    fontSize: Typography.large,
    color: Colors.primary,
    fontWeight: '600',
    fontFamily: 'PlayfairDisplay-SemiBold',
    marginBottom: 4,
    textAlign: 'center',
  },
  ayahReference: {
    fontSize: Typography.regular,
    color: Colors.tertiary,
    fontFamily: 'Lato-Regular',
    fontStyle: 'italic',
    textAlign: 'center',
  },
  header: {
    alignItems: 'center',
    marginBottom: 32,
  },
  avatarContainer: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: Colors.primary,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 16,
  },
  avatarImage: {
    width: 100,
    height: 100,
    borderRadius: 50,
    marginBottom: 16,
  },
  name: {
    fontSize: Typography.xlarge,
    fontWeight: '600',
    fontFamily: 'PlayfairDisplay-SemiBold',
    color: Colors.primary,
    marginBottom: 4,
  },
  email: {
    fontSize: Typography.regular,
    fontFamily: 'Lato-Regular',
    color: Colors.secondary,
  },
  bio: {
    fontSize: Typography.regular,
    fontFamily: 'Lato-Regular',
    color: Colors.secondary,
    marginTop: 12,
    textAlign: 'center',
    paddingHorizontal: 32,
    lineHeight: 20,
  },
  editProfileButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.white,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: Colors.primary,
    gap: 8,
    marginBottom: 16,
  },
  editProfileText: {
    fontSize: Typography.medium,
    fontWeight: '600',
    fontFamily: 'Lato-Bold',
    color: Colors.primary,
  },
  quickActions: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 24,
  },
  quickActionButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.white,
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: Colors.subtle,
    gap: 8,
  },
  quickActionText: {
    fontSize: Typography.regular,
    fontWeight: '600',
    fontFamily: 'Lato-Bold',
    color: Colors.primary,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: Typography.large,
    fontWeight: '600',
    fontFamily: 'PlayfairDisplay-SemiBold',
    color: Colors.primary,
    marginBottom: 12,
  },
  card: {
    backgroundColor: Colors.white,
    padding: 20,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: Colors.subtle,
  },
  tagline: {
    fontSize: Typography.medium,
    fontWeight: '600',
    fontFamily: 'PlayfairDisplay-SemiBold',
    color: Colors.primary,
    textAlign: 'center',
    marginBottom: 16,
    fontStyle: 'italic',
  },
  aboutText: {
    fontSize: Typography.regular,
    fontFamily: 'Lato-Regular',
    color: Colors.secondary,
    lineHeight: 22,
    marginBottom: 12,
  },
  noteCard: {
    flexDirection: 'row',
    backgroundColor: Colors.cardBg,
    padding: 16,
    borderRadius: 12,
    gap: 12,
    borderWidth: 1,
    borderColor: Colors.accent,
  },
  noteText: {
    flex: 1,
    fontSize: Typography.small,
    fontFamily: 'Lato-Regular',
    color: Colors.secondary,
    lineHeight: 18,
  },
  logoutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    padding: 16,
    borderRadius: 12,
    gap: 8,
    marginTop: 8,
  },
  logoutText: {
    color: Colors.white,
    fontSize: Typography.medium,
    fontWeight: '600',
    fontFamily: 'Lato-Bold',
  },
});
