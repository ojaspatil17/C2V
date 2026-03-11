import React from 'react';
import { Stack } from 'expo-router';
import { AuthProvider } from '../context/AuthContext';
import FlashMessage from 'react-native-flash-message';

export default function RootLayout() {
  return (
    <AuthProvider>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="login" />
        <Stack.Screen name="register" />
        <Stack.Screen name="customer" />
        <Stack.Screen name="vendor" />
      </Stack>
      <FlashMessage position="top" />
    </AuthProvider>
  );
}
