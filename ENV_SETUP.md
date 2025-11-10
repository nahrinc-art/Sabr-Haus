# Environment Variables Setup

## For Local Development:

### Backend (.env)
1. Copy `backend/.env.example` to `backend/.env`
2. Fill in your values:
   - OpenAI API key
   - Gmail credentials (for password reset)
   - MongoDB connection (use provided or your own)

### Frontend (.env)
1. Copy `frontend/.env.example` to `frontend/.env`
2. Update `EXPO_PUBLIC_BACKEND_URL` to point to your backend

## For Production Deployment:

### On Emergent:
- Environment variables are already configured
- Backend URL: https://islamic-growth-1.emergentagent.com

### For Mobile App (EAS Build):
- Update `eas.json` with your production backend URL
- Follow `DEPLOYMENT_GUIDE.md` for detailed instructions

## Security Notes:
- Never commit `.env` files to Git
- Never share your API keys publicly
- Rotate keys if accidentally exposed
