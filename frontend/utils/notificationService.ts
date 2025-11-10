import * as Notifications from 'expo-notifications';
import * as Device from 'expo-device';
import Constants from 'expo-constants';
import { Platform } from 'react-native';

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

// Configure how notifications are handled when app is in foreground
Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: true,
    shouldPlaySound: true,
    shouldSetBadge: true,
  }),
});

/**
 * Register for push notifications and get FCM token
 */
export async function registerForPushNotificationsAsync(): Promise<string | undefined> {
  let token;

  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync('default', {
      name: 'default',
      importance: Notifications.AndroidImportance.MAX,
      vibrationPattern: [0, 250, 250, 250],
      lightColor: '#FF231F7C',
    });
  }

  if (Device.isDevice) {
    const { status: existingStatus } = await Notifications.getPermissionsAsync();
    let finalStatus = existingStatus;

    if (existingStatus !== 'granted') {
      const { status } = await Notifications.requestPermissionsAsync();
      finalStatus = status;
    }

    if (finalStatus !== 'granted') {
      alert('Failed to get push notification permissions!');
      return;
    }

    // Get the Expo push token
    token = (await Notifications.getExpoPushTokenAsync({
      projectId: Constants.expoConfig?.extra?.eas?.projectId || 'your-project-id',
    })).data;

    console.log('Expo Push Token:', token);
  } else {
    console.log('Must use physical device for Push Notifications');
  }

  return token;
}

/**
 * Register FCM token with backend
 */
export async function registerTokenWithBackend(token: string, authToken: string): Promise<boolean> {
  try {
    const response = await fetch(`${BACKEND_URL}/api/notification-settings/fcm-token`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken}`,
      },
      body: JSON.stringify({ fcm_token: token }),
    });

    if (response.ok) {
      console.log('FCM token registered with backend');
      return true;
    } else {
      console.error('Failed to register token with backend:', response.status);
      return false;
    }
  } catch (error) {
    console.error('Error registering token:', error);
    return false;
  }
}

/**
 * Update notification settings on backend
 */
export async function updateNotificationSettings(settings: any, authToken: string): Promise<boolean> {
  try {
    const response = await fetch(`${BACKEND_URL}/api/notification-settings`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken}`,
      },
      body: JSON.stringify(settings),
    });

    return response.ok;
  } catch (error) {
    console.error('Error updating notification settings:', error);
    return false;
  }
}

/**
 * Get notification settings from backend
 */
export async function getNotificationSettings(authToken: string): Promise<any | null> {
  try {
    const response = await fetch(`${BACKEND_URL}/api/notification-settings`, {
      headers: {
        'Authorization': `Bearer ${authToken}`,
      },
    });

    if (response.ok) {
      return await response.json();
    }
    return null;
  } catch (error) {
    console.error('Error fetching notification settings:', error);
    return null;
  }
}

/**
 * Update user's location for prayer times
 */
export async function updateLocation(city: string, country: string, authToken: string): Promise<boolean> {
  try {
    const response = await fetch(`${BACKEND_URL}/api/notification-settings/location`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authToken}`,
      },
      body: JSON.stringify({ city, country }),
    });

    return response.ok;
  } catch (error) {
    console.error('Error updating location:', error);
    return false;
  }
}

/**
 * Get prayer times for user's location
 */
export async function getPrayerTimes(authToken: string): Promise<any | null> {
  try {
    const response = await fetch(`${BACKEND_URL}/api/prayer-times`, {
      headers: {
        'Authorization': `Bearer ${authToken}`,
      },
    });

    if (response.ok) {
      return await response.json();
    }
    return null;
  } catch (error) {
    console.error('Error fetching prayer times:', error);
    return null;
  }
}
