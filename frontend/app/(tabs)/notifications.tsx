import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Switch,
  Alert,
  ActivityIndicator,
  TextInput,
  Platform,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { Colors } from '../../constants/Theme';
import { useAuth } from '../../contexts/AuthContext';
import Constants from 'expo-constants';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

interface Reminder {
  id: string;
  time: string;
  content_type: string;
  enabled: boolean;
}

const CONTENT_TYPES = [
  { value: 'ayah', label: 'Quran Ayah', icon: 'book', color: Colors.accent },
  { value: 'hadith', label: 'Hadith', icon: 'bookmark', color: Colors.cardBg },
  { value: 'dhikr', label: 'Dhikr', icon: 'time', color: Colors.accent },
  { value: 'gratitude', label: 'Daily Gratitude', icon: 'heart', color: Colors.cardBg },
];

export default function Notifications() {
  const { token } = useAuth();
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [loading, setLoading] = useState(true);
  const [customHour, setCustomHour] = useState('8');
  const [customMinute, setCustomMinute] = useState('00');
  const [customPeriod, setCustomPeriod] = useState<'AM' | 'PM'>('AM');
  const [selectedContentType, setSelectedContentType] = useState('dhikr');

  useEffect(() => {
    if (token) {
      loadReminders();
    }
  }, [token]);

  const loadReminders = async () => {
    if (!token) {
      console.log('No token available, skipping reminder load');
      setLoading(false);
      return;
    }
    
    try {
      console.log('Loading reminders for current user...');
      const response = await fetch(`${BACKEND_URL}/api/reminders`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        console.log(`Loaded ${data.length} reminders for current user`);
        setReminders(data);
      } else {
        console.error('Failed to load reminders, status:', response.status);
      }
    } catch (error) {
      console.error('Failed to load reminders:', error);
    } finally {
      setLoading(false);
    }
  };

  const convertTo24Hour = (hour: string, minute: string, period: 'AM' | 'PM'): string => {
    let hour24 = parseInt(hour);
    if (period === 'PM' && hour24 !== 12) {
      hour24 += 12;
    } else if (period === 'AM' && hour24 === 12) {
      hour24 = 0;
    }
    return `${hour24.toString().padStart(2, '0')}:${minute}`;
  };

  const addReminder = async () => {
    // Validate hour input
    const hourInt = parseInt(customHour);
    if (hourInt < 1 || hourInt > 12) {
      Alert.alert('Invalid Hour', 'Please enter an hour between 1 and 12');
      return;
    }
    
    // Convert to 24-hour format
    const timeToUse = convertTo24Hour(customHour, customMinute, customPeriod);

    try {
      console.log('Adding reminder with time:', timeToUse);
      const response = await fetch(`${BACKEND_URL}/api/reminders`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          time: timeToUse,
          content_type: selectedContentType,
          enabled: true,
        }),
      });

      if (response.ok) {
        await loadReminders();
        setCustomHour('8');
        setCustomMinute('00');
        setCustomPeriod('AM');
        Alert.alert('Success', 'Daily reminder added!');
      } else {
        const errorText = await response.text();
        console.error('Add reminder failed:', errorText);
        Alert.alert('Error', 'Failed to add reminder');
      }
    } catch (error) {
      console.error('Failed to add reminder:', error);
      Alert.alert('Error', 'Something went wrong');
    }
  };

  const deleteReminder = async (reminderId: string) => {
    try {
      console.log('=== DELETE REMINDER ===');
      console.log('Reminder ID to delete:', reminderId);
      console.log('Backend URL:', BACKEND_URL);
      console.log('Full URL:', `${BACKEND_URL}/api/reminders/${reminderId}`);
      console.log('Token exists:', !!token);
      
      const response = await fetch(`${BACKEND_URL}/api/reminders/${reminderId}`, {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      console.log('Delete response status:', response.status);
      console.log('Delete response ok:', response.ok);

      if (response.ok) {
        console.log('Delete successful, reloading reminders...');
        // Remove from local state immediately for instant feedback
        setReminders(prev => prev.filter(r => r.id !== reminderId));
        console.log('Local state updated, now reloading from backend...');
        // Then reload from backend to confirm
        await loadReminders();
        console.log('Reload complete!');
      } else {
        const errorText = await response.text();
        console.error('Delete failed with status:', response.status);
        console.error('Error message:', errorText);
        Alert.alert('Error', `Failed to delete reminder: ${response.status}`);
      }
    } catch (error) {
      console.error('Exception during delete:', error);
      Alert.alert('Error', 'Something went wrong: ' + error);
    }
  };

  const confirmDelete = (reminderId: string) => {
    console.log('=== CONFIRM DELETE CALLED ===');
    console.log('Reminder ID:', reminderId);
    
    // Use native confirm for web compatibility
    if (Platform.OS === 'web') {
      if (window.confirm('Are you sure you want to delete this reminder?')) {
        console.log('User confirmed delete (web), calling deleteReminder...');
        deleteReminder(reminderId);
      }
    } else {
      // Use Alert for mobile
      Alert.alert(
        'Delete Reminder',
        'Are you sure you want to delete this reminder?',
        [
          { text: 'Cancel', style: 'cancel' },
          {
            text: 'Delete',
            style: 'destructive',
            onPress: () => {
              console.log('User confirmed delete (mobile), calling deleteReminder...');
              deleteReminder(reminderId);
            },
          },
        ]
      );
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

  const getContentTypeInfo = (type: string) => {
    return CONTENT_TYPES.find(ct => ct.value === type) || CONTENT_TYPES[0];
  };

  return (
    <SafeAreaView style={styles.container} edges={['bottom']}>
      <ScrollView contentContainerStyle={styles.content}>
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="notifications" size={32} color={Colors.primary} />
          <Text style={styles.headerTitle}>Daily Spiritual Reminders</Text>
          <Text style={styles.headerSubtitle}>
            Stay connected with daily spiritual nourishment
          </Text>
        </View>

        {/* Add New Reminder */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Create New Reminder</Text>
          
          {/* Time Selection */}
          <Text style={styles.label}>Set Time</Text>
          <View style={styles.customTimeContainer}>
            <View style={styles.timePickerRow}>
              <View style={styles.timePickerItem}>
                <Text style={styles.timePickerLabel}>Hour</Text>
                <TextInput
                  style={[styles.timePickerInput, styles.timePickerInputActive]}
                  value={customHour}
                  onChangeText={(text) => {
                    // Only allow numbers 1-12
                    const num = text.replace(/[^0-9]/g, '');
                    if (num === '' || (parseInt(num) >= 1 && parseInt(num) <= 12)) {
                      setCustomHour(num);
                    }
                  }}
                  keyboardType="number-pad"
                  maxLength={2}
                  placeholder="8"
                  placeholderTextColor={Colors.tertiary}
                />
              </View>
              
              <Text style={styles.timeSeparator}>:</Text>
              
              <View style={styles.timePickerItem}>
                <Text style={styles.timePickerLabel}>Min</Text>
                <TextInput
                  style={[styles.timePickerInput, styles.timePickerInputActive]}
                  value={customMinute}
                  onChangeText={(text) => {
                    const num = text.replace(/[^0-9]/g, '');
                    setCustomMinute(num);
                  }}
                  onBlur={() => {
                    // Format on blur
                    if (customMinute) {
                      const val = parseInt(customMinute);
                      if (val >= 0 && val <= 59) {
                        setCustomMinute(val.toString().padStart(2, '0'));
                      } else {
                        setCustomMinute('00');
                      }
                    } else {
                      setCustomMinute('00');
                    }
                  }}
                  keyboardType="number-pad"
                  maxLength={2}
                  placeholder="00"
                  placeholderTextColor={Colors.tertiary}
                />
              </View>
              
              <View style={styles.periodContainer}>
                <TouchableOpacity
                  style={[styles.periodButton, customPeriod === 'AM' && styles.periodButtonActive]}
                  onPress={() => {
                    setCustomPeriod('AM');
                  }}
                >
                  <Text style={[styles.periodText, customPeriod === 'AM' && styles.periodTextActive]}>AM</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={[styles.periodButton, customPeriod === 'PM' && styles.periodButtonActive]}
                  onPress={() => {
                    setCustomPeriod('PM');
                  }}
                >
                  <Text style={[styles.periodText, customPeriod === 'PM' && styles.periodTextActive]}>PM</Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>

          {/* Content Type Selection */}
          <Text style={styles.label}>Select Content Type</Text>
          <View style={styles.contentTypeGrid}>
            {CONTENT_TYPES.map((type) => (
              <TouchableOpacity
                key={type.value}
                style={[
                  styles.contentTypeCard,
                  selectedContentType === type.value && styles.contentTypeCardSelected,
                  { borderColor: type.color },
                ]}
                onPress={() => setSelectedContentType(type.value)}
              >
                <View style={[styles.iconCircle, { backgroundColor: type.color }]}>
                  <Ionicons 
                    name={type.icon as any} 
                    size={24} 
                    color="white" 
                  />
                </View>
                <Text style={styles.contentTypeLabel}>{type.label}</Text>
              </TouchableOpacity>
            ))}
          </View>

          {/* Add Button */}
          <TouchableOpacity style={styles.addButton} onPress={addReminder}>
            <Ionicons name="add-circle" size={24} color="white" />
            <Text style={styles.addButtonText}>Add Reminder</Text>
          </TouchableOpacity>
        </View>

        {/* Active Reminders */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Active Reminders</Text>
          
          {reminders.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="notifications-off-outline" size={48} color={Colors.subtle} />
              <Text style={styles.emptyText}>No reminders yet</Text>
              <Text style={styles.emptySubtext}>
                Create your first daily spiritual reminder above
              </Text>
            </View>
          ) : (
            reminders.map((reminder) => {
              const contentInfo = getContentTypeInfo(reminder.content_type);
              return (
                <View key={reminder.id} style={styles.reminderCard}>
                  <View style={[styles.reminderIcon, { backgroundColor: contentInfo.color }]}>
                    <Ionicons name={contentInfo.icon as any} size={24} color="white" />
                  </View>
                  
                  <View style={styles.reminderContent}>
                    <Text style={styles.reminderLabel}>{contentInfo.label}</Text>
                    <View style={styles.reminderTimeRow}>
                      <Ionicons name="time" size={16} color={Colors.secondary} />
                      <Text style={styles.reminderTime}>{reminder.time}</Text>
                    </View>
                  </View>

                  <TouchableOpacity
                    style={styles.deleteButton}
                    onPress={() => {
                      console.log('DELETE BUTTON CLICKED!', reminder.id);
                      confirmDelete(reminder.id);
                    }}
                    activeOpacity={0.6}
                  >
                    <View style={styles.deleteButtonInner}>
                      <Ionicons name="trash-outline" size={20} color="Colors.error" />
                      <Text style={styles.deleteButtonText}>Delete</Text>
                    </View>
                  </TouchableOpacity>
                </View>
              );
            })
          )}
        </View>

        {/* Info Card */}
        <View style={styles.infoCard}>
          <Ionicons name="information-circle" size={24} color="Colors.cardBg" />
          <Text style={styles.infoText}>
            Note: Notifications will be delivered at your selected times. Make sure to enable notifications in your device settings.
          </Text>
        </View>
      </ScrollView>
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
    lineHeight: 20,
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
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: 'Colors.secondary',
    marginBottom: 12,
    marginTop: 8,
  },
  contentTypeGrid: {
    gap: 12,
    marginBottom: 16,
  },
  contentTypeCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    borderWidth: 2,
    borderColor: '#F3F4F6',
  },
  contentTypeCardSelected: {
    backgroundColor: Colors.cardBg,
    borderWidth: 2,
  },
  iconCircle: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  contentTypeLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
  },
  addButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    borderRadius: 12,
    padding: 16,
    marginTop: 8,
  },
  addButtonText: {
    marginLeft: 8,
    fontSize: 16,
    fontWeight: '600',
    color: 'white',
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 32,
    backgroundColor: 'white',
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  emptyText: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.secondary,
    marginTop: 12,
  },
  emptySubtext: {
    fontSize: 14,
    color: Colors.tertiary,
    marginTop: 4,
    textAlign: 'center',
  },
  reminderCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  reminderIcon: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  reminderContent: {
    flex: 1,
  },
  reminderLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.primary,
    marginBottom: 4,
  },
  reminderTimeRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  reminderTime: {
    fontSize: 14,
    color: Colors.secondary,
    marginLeft: 4,
  },
  deleteButton: {
    padding: 8,
    backgroundColor: '#FEE2E2',
    borderRadius: 8,
    marginLeft: 8,
  },
  deleteButtonInner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  deleteButtonText: {
    fontSize: 12,
    fontWeight: '600',
    color: 'Colors.error',
  },
  infoCard: {
    flexDirection: 'row',
    backgroundColor: '#EFF6FF',
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: '#DBEAFE',
    marginBottom: 16,
  },
  infoText: {
    flex: 1,
    marginLeft: 12,
    fontSize: 13,
    color: 'Colors.primary',
    lineHeight: 18,
  },
  customTimeContainer: {
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: '#F3F4F6',
  },
  customTimeHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
  },
  customTimeLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: 'Colors.secondary',
    marginLeft: 8,
  },
  timePickerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
  },
  timePickerItem: {
    alignItems: 'center',
  },
  timePickerLabel: {
    fontSize: 12,
    color: Colors.secondary,
    marginBottom: 4,
    fontWeight: '600',
  },
  timePickerInput: {
    backgroundColor: Colors.cardBg,
    borderRadius: 8,
    padding: 12,
    fontSize: 20,
    fontWeight: '600',
    color: Colors.primary,
    borderWidth: 2,
    borderColor: '#F3F4F6',
    width: 60,
    textAlign: 'center',
  },
  timePickerInputActive: {
    borderColor: Colors.primary,
    backgroundColor: '#F0F9F4',
  },
  timeSeparator: {
    fontSize: 24,
    fontWeight: 'bold',
    color: Colors.secondary,
    marginTop: 20,
  },
  periodContainer: {
    flexDirection: 'column',
    gap: 4,
    marginTop: 20,
  },
  periodButton: {
    backgroundColor: '#F3F4F6',
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#F3F4F6',
  },
  periodButtonActive: {
    backgroundColor: '#F0F9F4',
    borderColor: Colors.primary,
  },
  periodText: {
    fontSize: 14,
    fontWeight: '600',
    color: Colors.secondary,
  },
  periodTextActive: {
    color: 'Colors.accent',
  },
});
