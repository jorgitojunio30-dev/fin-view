import { initializeApp } from 'firebase/app';
import { getAuth, connectAuthEmulator } from 'firebase/auth';
import { getFirestore, connectFirestoreEmulator } from 'firebase/firestore';

// Credenciais do projeto Firebase
const firebaseConfig = {
  apiKey: "AIzaSyB_xUt1d2n7h14i9yWHYlGohl3njag7g7A",
  authDomain: "fin-view-d7df8.firebaseapp.com",
  projectId: "fin-view-d7df8",
  storageBucket: "fin-view-d7df8.firebasestorage.app",
  messagingSenderId: "567336348022",
  appId: "1:567336348022:web:87c3f82efe3cd198e43257",
  measurementId: "G-QHN31QE2W6"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);

// Desenvolvimento local: usa o Firebase Emulator em vez do projeto real.
// Ative com VITE_USE_EMULATOR=true no .env (ver README).
if (import.meta.env.VITE_USE_EMULATOR === 'true') {
  connectAuthEmulator(auth, 'http://127.0.0.1:9099', { disableWarnings: true });
  connectFirestoreEmulator(db, '127.0.0.1', 8080);
}
export default app;
