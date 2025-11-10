# Sabr Haus Mobile App Deployment Guide

## Prerequisites

Before deploying, you'll need:

1. **Expo Account** (free)
   - Sign up at https://expo.dev
   
2. **Apple Developer Account** (for iOS) - $99/year
   - https://developer.apple.com
   
3. **Google Play Console Account** (for Android) - $25 one-time
   - https://play.google.com/console

4. **Deployed Backend URL**
   - Deploy your backend on Emergent first
   - You'll get a permanent URL like: `https://sabr-haus.app.emergentagent.com`

---

## Step 1: Deploy Backend on Emergent

1. Go to your Emergent dashboard
2. Click **"Deploy"** button
3. Wait ~10 minutes for deployment
4. **Copy your deployed backend URL** - you'll need it!

Example URL: `https://sabr-haus.app.emergentagent.com`

---

## Step 2: Install EAS CLI

On your local machine (not in this container), run:

```bash
npm install -g eas-cli
```

---

## Step 3: Login to Expo

```bash
eas login
```

Enter your Expo account credentials.

---

## Step 4: Configure Your Project

1. **Download your project files** from Emergent
2. Navigate to the `frontend` folder
3. **Update `eas.json`** - Replace `YOUR_DEPLOYED_BACKEND_URL_HERE` with your actual deployed URL:

```json
{
  "build": {
    "production": {
      "env": {
        "EXPO_PUBLIC_BACKEND_URL": "https://your-actual-deployed-url.emergentagent.com"
      }
    }
  }
}
```

4. **Run this command to link your project:**

```bash
cd frontend
eas init
```

This will give you a project ID. Copy it!

5. **Update `app.json`** - Replace `YOUR_PROJECT_ID_HERE` with the ID from step 4.

---

## Step 5: Create App Icons & Splash Screen

You need proper app icons. You can use https://www.appicon.co to generate all sizes.

**Required:**
- `icon.png` - 1024x1024px
- `adaptive-icon.png` - 1024x1024px (Android)
- `splash-icon.png` - Logo for splash screen

Place these in: `frontend/assets/images/`

---

## Step 6: Build for iOS

```bash
eas build --platform ios --profile production
```

**First time:**
- EAS will ask you to create credentials
- Choose "Let Expo handle credentials" (easiest)
- It will generate certificates automatically

**Build time:** ~15-20 minutes

**Output:** Download URL for `.ipa` file

---

## Step 7: Build for Android

```bash
eas build --platform android --profile production
```

**First time:**
- Choose "Let Expo handle credentials"
- It will generate keystore automatically

**Build time:** ~10-15 minutes

**Output:** Download URL for `.aab` file (Android App Bundle)

---

## Step 8: Test Your Builds

### For iOS:
```bash
eas build --platform ios --profile preview
```
Then install on your iPhone using the QR code.

### For Android:
```bash
eas build --platform android --profile preview
```
Download and install the APK on your Android device.

---

## Step 9: Submit to App Stores

### iOS - Apple App Store

1. **Prepare App Store listing:**
   - App name: "Sabr Haus"
   - Description: Write your app description
   - Keywords: spiritual, muslim, growth, sabr, prayer, journal
   - Screenshots: Take screenshots on iPhone (required sizes)
   - Privacy policy URL (required)

2. **Submit with EAS:**
```bash
eas submit --platform ios
```

You'll need:
- Apple ID email
- App-specific password (generate in Apple ID settings)

3. **Review process:** 1-7 days

### Android - Google Play Store

1. **Prepare Play Store listing:**
   - App name: "Sabr Haus"
   - Short description (80 chars)
   - Full description (4000 chars)
   - Screenshots (required)
   - Feature graphic (1024x500px)
   - Privacy policy URL (required)

2. **Submit with EAS:**
```bash
eas submit --platform android
```

You'll need:
- Google Play Console JSON key file

3. **Review process:** Few hours to 1-2 days

---

## Step 10: Update Your App (Future)

When you make changes:

1. **Increment version numbers** in `app.json`:
   - `version`: "1.0.1" (user-facing)
   - iOS `buildNumber`: "2"
   - Android `versionCode`: 2

2. **Build again:**
```bash
eas build --platform all --profile production
```

3. **Submit updates:**
```bash
eas submit --platform all
```

---

## Important Notes

### App Store Requirements

**Both iOS & Android need:**
- Privacy Policy URL (create one at https://privacypolicygenerator.info)
- App icon (1024x1024px)
- Screenshots (multiple sizes)
- App description
- Content rating

**iOS specific:**
- Support URL
- Marketing URL (optional)
- Demo account credentials (for review)

**Android specific:**
- Feature graphic
- Short description (80 chars max)

### Cost Summary

- **Apple Developer:** $99/year
- **Google Play:** $25 one-time
- **Emergent Backend:** 50 credits/month
- **EAS Build:** Free (limited builds) or $29/month (unlimited)

### Testing Before Submission

Always test:
1. ✅ User registration & login
2. ✅ Password reset email
3. ✅ All main features work
4. ✅ App doesn't crash
5. ✅ Backend API calls work
6. ✅ Images upload properly
7. ✅ Notifications work (if enabled)

---

## Troubleshooting

**Build fails?**
- Check `eas build` logs
- Ensure all dependencies are compatible
- Run `yarn install` and try again

**App crashes on launch?**
- Check backend URL is correct in `eas.json`
- Verify environment variables are set
- Test with `eas build --profile preview` first

**Submission rejected?**
- Read rejection reason carefully
- Fix issues and resubmit
- Common issues: missing privacy policy, inadequate screenshots, crashes

---

## Support

- **Expo Documentation:** https://docs.expo.dev
- **EAS Build:** https://docs.expo.dev/build/introduction/
- **Emergent Support:** Available in your dashboard

---

## Quick Command Reference

```bash
# Install EAS CLI
npm install -g eas-cli

# Login
eas login

# Initialize project
eas init

# Build for both platforms
eas build --platform all --profile production

# Build for iOS only
eas build --platform ios --profile production

# Build for Android only
eas build --platform android --profile production

# Preview build (test)
eas build --platform all --profile preview

# Submit to stores
eas submit --platform all

# Check build status
eas build:list
```

---

**Your app is ready for the world! 🎉**

Good luck with your Sabr Haus deployment!
