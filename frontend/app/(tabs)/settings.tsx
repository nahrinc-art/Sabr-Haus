import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Alert,
  ActivityIndicator,
  TextInput,
  Modal,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { Colors } from '../../constants/Theme';
import { useAuth } from '../../contexts/AuthContext';
import CustomSwitch from '../../components/CustomSwitch';
import {
  registerForPushNotificationsAsync,
  registerTokenWithBackend,
  getNotificationSettings,
  updateNotificationSettings,
  updateLocation,
  getPrayerTimes,
} from '../../utils/notificationService';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

// Popular cities for quick selection
const CITIES = [
  { city: 'Mecca', country: 'Saudi Arabia', code: 'SA' },
  { city: 'Medina', country: 'Saudi Arabia', code: 'SA' },
  { city: 'Riyadh', country: 'Saudi Arabia', code: 'SA' },
  { city: 'Cairo', country: 'Egypt', code: 'EG' },
  { city: 'Istanbul', country: 'Turkey', code: 'TR' },
  { city: 'Dubai', country: 'UAE', code: 'AE' },
  { city: 'Karachi', country: 'Pakistan', code: 'PK' },
  { city: 'Lahore', country: 'Pakistan', code: 'PK' },
  { city: 'Jakarta', country: 'Indonesia', code: 'ID' },
  { city: 'Kuala Lumpur', country: 'Malaysia', code: 'MY' },
  { city: 'London', country: 'UK', code: 'GB' },
  { city: 'New York', country: 'USA', code: 'US' },
  { city: 'Los Angeles', country: 'USA', code: 'US' },
  { city: 'Chicago', country: 'USA', code: 'US' },
  { city: 'Houston', country: 'USA', code: 'US' },
  { city: 'Toronto', country: 'Canada', code: 'CA' },
  { city: 'Sydney', country: 'Australia', code: 'AU' },
];

export default function Settings() {
  const { token } = useAuth();
  const [loading, setLoading] = useState(true);
  const [notificationsEnabled, setNotificationsEnabled] = useState(false);
  const [fcmToken, setFcmToken] = useState<string | null>(null);
  
  // Notification toggles
  const [prayerEnabled, setPrayerEnabled] = useState(true);
  const [gratitudeEnabled, setGratitudeEnabled] = useState(true);
  const [ayahEnabled, setAyahEnabled] = useState(true);
  const [hadithEnabled, setHadithEnabled] = useState(true);
  
  // Prayer preferences
  const [prayerPrefs, setPrayerPrefs] = useState({
    fajr: true,
    dhuhr: true,
    asr: true,
    maghrib: true,
    isha: true,
  });
  
  // Location
  const [selectedCity, setSelectedCity] = useState<string>('');
  const [selectedCountry, setSelectedCountry] = useState<string>('');
  const [showCityModal, setShowCityModal] = useState(false);
  
  // Prayer times
  const [prayerTimes, setPrayerTimes] = useState<any>(null);
  const [loadingPrayerTimes, setLoadingPrayerTimes] = useState(false);

  useEffect(() => {
    if (token) {
      loadSettings();
    }
  }, [token]);

  const loadSettings = async () => {
    try {
      const settings = await getNotificationSettings(token!);
      if (settings) {
        setPrayerEnabled(settings.prayer_enabled);
        setGratitudeEnabled(settings.gratitude_enabled);
        setAyahEnabled(settings.ayah_enabled);
        setHadithEnabled(settings.hadith_enabled);
        setPrayerPrefs(settings.prayer_preferences || prayerPrefs);
        setSelectedCity(settings.city || '');
        setSelectedCountry(settings.country || '');
        setFcmToken(settings.fcm_token);
        setNotificationsEnabled(!!settings.fcm_token);
        
        // Load prayer times if location is set
        if (settings.city && settings.country) {
          loadPrayerTimes();
        }
      }
    } catch (error) {
      console.error('Failed to load settings:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadPrayerTimes = async () => {
    setLoadingPrayerTimes(true);
    try {
      const times = await getPrayerTimes(token!);
      if (times) {
        setPrayerTimes(times);
      }
    } catch (error) {
      console.error('Failed to load prayer times:', error);
    } finally {
      setLoadingPrayerTimes(false);
    }
  };

  const handleEnableNotifications = async () => {
    try {
      const pushToken = await registerForPushNotificationsAsync();
      
      if (pushToken) {
        const success = await registerTokenWithBackend(pushToken, token!);
        if (success) {
          setFcmToken(pushToken);
          setNotificationsEnabled(true);
          Alert.alert('Success', 'Push notifications enabled!');
        } else {
          Alert.alert('Error', 'Failed to register with server');
        }
      }
    } catch (error) {
      console.error('Error enabling notifications:', error);
      Alert.alert('Error', 'Failed to enable notifications');
    }
  };

  const handleSaveSettings = async () => {
    try {
      const settings = {
        user_id: '', // Backend will fill this
        fcm_token: fcmToken,
        city: selectedCity,
        country: selectedCountry,
        prayer_enabled: prayerEnabled,
        prayer_preferences: prayerPrefs,
        gratitude_enabled: gratitudeEnabled,
        ayah_enabled: ayahEnabled,
        hadith_enabled: hadithEnabled,
      };

      const success = await updateNotificationSettings(settings, token!);
      if (success) {
        Alert.alert('Success', 'Settings saved!');
      } else {
        Alert.alert('Error', 'Failed to save settings');
      }
    } catch (error) {
      console.error('Error saving settings:', error);
      Alert.alert('Error', 'Something went wrong');
    }
  };

  const handleSelectCity = async (city: string, country: string, code: string) => {
    setSelectedCity(city);
    setSelectedCountry(code);
    setShowCityModal(false);
    
    // Save location
    const success = await updateLocation(city, code, token!);
    if (success) {
      // Reload prayer times
      await loadPrayerTimes();
    }
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.centerContainer}>
          <ActivityIndicator size="large" color={Colors.primary} />
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      <ScrollView contentContainerStyle={styles.content}>
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="settings" size={32} color={Colors.primary} />
          <Text style={styles.headerTitle}>Notification Settings</Text>
          <Text style={styles.headerSubtitle}>
            Customize your spiritual reminders
          </Text>
        </View>

        {/* Enable Notifications */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Push Notifications</Text>
          {!notificationsEnabled ? (
            <TouchableOpacity style={styles.enableButton} onPress={handleEnableNotifications}>
              <Ionicons name="notifications" size={24} color="white" />
              <Text style={styles.enableButtonText}>Enable Push Notifications</Text>
            </TouchableOpacity>
          ) : (
            <View style={styles.enabledCard}>
              <Ionicons name="checkmark-circle" size={24} color={Colors.accent} />
              <Text style={styles.enabledText}>Notifications Enabled</Text>
            </View>
          )}
        </View>

        {/* Location Selection */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Location for Prayer Times</Text>
          <TouchableOpacity 
            style={styles.locationCard}
            onPress={() => setShowCityModal(true)}
          >
            <Ionicons name="location" size={24} color={Colors.primary} />
            <View style={styles.locationInfo}>
              <Text style={styles.locationLabel}>Selected City</Text>
              <Text style={styles.locationValue}>
                {selectedCity || 'Tap to select city'}
              </Text>
            </View>
            <Ionicons name="chevron-forward" size={24} color={Colors.tertiary} />
          </TouchableOpacity>
        </View>

        {/* Prayer Times */}
        {prayerTimes && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Today's Prayer Times</Text>
            <View style={styles.prayerTimesCard}>
              {['fajr', 'dhuhr', 'asr', 'maghrib', 'isha'].map((prayer) => (
                <View key={prayer} style={styles.prayerTimeRow}>
                  <Text style={styles.prayerName}>
                    {prayer.charAt(0).toUpperCase() + prayer.slice(1)}
                  </Text>
                  <Text style={styles.prayerTime}>
                    {prayerTimes[prayer]}
                  </Text>
                </View>
              ))}
            </View>
          </View>
        )}

        {/* Prayer Reminders */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Prayer Reminders</Text>
          
          <View style={styles.notificationCard}>
            <View style={styles.notificationHeader}>
              <View style={styles.notificationTitleRow}>
                <Ionicons name="time" size={24} color="Colors.accent" />
                <Text style={styles.notificationTitle}>Enable Prayer Reminders</Text>
              </View>
              <CustomSwitch
                value={prayerEnabled}
                onValueChange={setPrayerEnabled}
              />
            </View>
            {prayerEnabled && (
              <View style={styles.prayerToggles}>
                <Text style={styles.prayerToggleHeader}>Select which prayers to be notified for:</Text>
                {Object.keys(prayerPrefs).map((prayer) => (
                  <View key={prayer} style={styles.prayerToggleRow}>
                    <Text style={styles.prayerToggleLabel}>
                      {prayer.charAt(0).toUpperCase() + prayer.slice(1)}
                    </Text>
                    <CustomSwitch
                      value={prayerPrefs[prayer as keyof typeof prayerPrefs]}
                      onValueChange={(val) => setPrayerPrefs({ ...prayerPrefs, [prayer]: val })}
                    />
                  </View>
                ))}
              </View>
            )}
          </View>
        </View>

        {/* Save Button */}
        <TouchableOpacity style={styles.saveButton} onPress={handleSaveSettings}>
          <Ionicons name="save" size={24} color="white" />
          <Text style={styles.saveButtonText}>Save Settings</Text>
        </TouchableOpacity>
      </ScrollView>

      {/* City Selection Modal */}
      <Modal
        visible={showCityModal}
        animationType="slide"
        transparent={true}
        onRequestClose={() => setShowCityModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Select Your City</Text>
              <TouchableOpacity onPress={() => setShowCityModal(false)}>
                <Ionicons name="close" size={28} color={Colors.primary} />
              </TouchableOpacity>
            </View>
            <ScrollView>
              {CITIES.map((item, index) => (
                <TouchableOpacity
                  key={index}
                  style={styles.cityItem}
                  onPress={() => handleSelectCity(item.city, item.country, item.code)}
                >
                  <Ionicons name="location" size={20} color={Colors.primary} />
                  <View style={styles.cityInfo}>
                    <Text style={styles.cityName}>{item.city}</Text>
                    <Text style={styles.countryName}>{item.country}</Text>
                  </View>
                  {selectedCity === item.city && (
                    <Ionicons name="checkmark-circle" size={24} color={Colors.accent} />
                  )}
                </TouchableOpacity>
              ))}
            </ScrollView>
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
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  content: {
    padding: 16,
  },
  header: {
    alignItems: 'center',
    paddingVertical: 24,
    paddingHorizontal: 16,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: '600',
    color: Colors.primary,
    marginTop: 12,
    marginBottom: 8,
    textAlign: 'center',
  },
  headerSubtitle: {
    fontSize: 14,
    color: Colors.secondary,
    textAlign: 'center',
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: Colors.primary,
    marginBottom: 16,
  },
  enableButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    borderRadius: 12,
    padding: 16,
  },
  enableButtonText: {
    marginLeft: 8,
    fontSize: 16,
    fontWeight: '600',
    color: 'white',
  },
  enabledCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#F0FDF4',
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#BBF7D0',
  },
  enabledText: {
    marginLeft: 12,
    fontSize: 16,
    fontWeight: '600',
    color: 'Colors.accent',
  },
  locationCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  locationInfo: {
    flex: 1,
    marginLeft: 12,
  },
  locationLabel: {
    fontSize: 12,
    color: Colors.secondary,
    marginBottom: 4,
  },
  locationValue: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
  },
  prayerTimesCard: {
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  prayerTimeRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  prayerName: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
  },
  prayerTime: {
    fontSize: 16,
    color: Colors.secondary,
  },
  notificationCard: {
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  notificationHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  notificationTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  notificationTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
    marginLeft: 12,
  },
  prayerToggles: {
    marginTop: 16,
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#F3F4F6',
  },
  prayerToggleHeader: {
    fontSize: 14,
    fontWeight: '600',
    color: 'Colors.secondary',
    marginBottom: 12,
  },
  prayerToggleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 8,
  },
  prayerToggleLabel: {
    fontSize: 14,
    color: Colors.secondary,
  },
  saveButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    borderRadius: 12,
    padding: 16,
    marginTop: 8,
    marginBottom: 32,
  },
  saveButtonText: {
    marginLeft: 8,
    fontSize: 16,
    fontWeight: '600',
    color: 'white',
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
    paddingTop: 24,
    maxHeight: '80%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 24,
    marginBottom: 16,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: Colors.primary,
  },
  cityItem: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#F3F4F6',
  },
  cityInfo: {
    flex: 1,
    marginLeft: 12,
  },
  cityName: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
  },
  countryName: {
    fontSize: 14,
    color: Colors.secondary,
    marginTop: 2,
  },
});
