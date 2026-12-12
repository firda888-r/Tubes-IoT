// Import the functions you need from the SDKs you need
import { initializeApp } from "firebase/app";
import { getDatabase } from "firebase/database";
import { getAuth } from "firebase/auth";

const firebaseConfig = {
  apiKey: "AIzaSyB5j-rvG0OmymVwrE6i-fwNZkmyngv9rmc",
  authDomain: "smart-medicine-box-1e4e2.firebaseapp.com",
  databaseURL: "https://smart-medicine-box-1e4e2-default-rtdb.firebaseio.com",
  projectId: "smart-medicine-box-1e4e2",
  storageBucket: "smart-medicine-box-1e4e2.firebasestorage.app",
  messagingSenderId: "361908805360",
  appId: "1:361908805360:web:cb01e7af3d4a551d1b2c35"
};

// Initialize Firebase
export const app = initializeApp(firebaseConfig);

// Initialize Realtime Database and export it as db
export const db = getDatabase(app);

// Initialize Firebase Auth and export it
export const auth = getAuth(app);

