import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { useAuth } from '../../context/AuthContext';
import { showMessage } from 'react-native-flash-message';

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface VendorService {
  _id: string;
  service_id: string;
  service_name: string;
  price: number;
  description: string;
  is_available: boolean;
}

interface Vendor {
  _id: string;
  shop_name: string;
  shop_address: string;
  opening_time: string;
  closing_time: string;
  rating: number;
  total_reviews: number;
  name: string;
  phone: string;
  email: string;
  services: VendorService[];
}

export default function VendorDetail() {
  const { vendor_id } = useLocalSearchParams();
  const router = useRouter();
  const { token } = useAuth();
  const [vendor, setVendor] = useState<Vendor | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [bookingLoading, setBookingLoading] = useState<string | null>(null);

  useEffect(() => {
    loadVendor();
  }, [vendor_id]);

  const loadVendor = async () => {
    try {
      const response = await axios.get(`${EXPO_PUBLIC_BACKEND_URL}/api/vendors/${vendor_id}`);
      setVendor(response.data);
    } catch (error) {
      console.error('Error loading vendor:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleBookService = async (service: VendorService) => {
    Alert.alert(
      'Book Service',
      `Book ${service.service_name} for ₹${service.price} (10% discount applied)?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Confirm',
          onPress: async () => {
            setBookingLoading(service._id);
            try {
              await axios.post(
                `${EXPO_PUBLIC_BACKEND_URL}/api/bookings`,
                {
                  vendor_id: vendor_id,
                  service_id: service.service_id,
                },
                {
                  headers: { Authorization: `Bearer ${token}` },
                }
              );
              showMessage({
                message: 'Booking created successfully!',
                description: 'The vendor will be notified',
                type: 'success',
              });
              router.push('/customer/bookings');
            } catch (error: any) {
              showMessage({
                message: 'Booking failed',
                description: error.response?.data?.detail || 'Please try again',
                type: 'danger',
              });
            } finally {
              setBookingLoading(null);
            }
          },
        },
      ]
    );
  };

  if (isLoading) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#007AFF" />
        </View>
      </SafeAreaView>
    );
  }

  if (!vendor) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.emptyState}>
          <Text>Vendor not found</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.container}>
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
            <Ionicons name="arrow-back" size={24} color="#000" />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Vendor Details</Text>
          <View style={{ width: 24 }} />
        </View>

        <ScrollView style={styles.content}>
          {/* Vendor Info */}
          <View style={styles.vendorCard}>
            <View style={styles.vendorIconLarge}>
              <Ionicons name="business" size={40} color="#007AFF" />
            </View>
            <Text style={styles.shopName}>{vendor.shop_name}</Text>
            <View style={styles.ratingContainer}>
              <Ionicons name="star" size={20} color="#FFB800" />
              <Text style={styles.rating}>
                {vendor.rating > 0 ? vendor.rating.toFixed(1) : 'New'}
              </Text>
              {vendor.total_reviews > 0 && (
                <Text style={styles.reviewCount}>({vendor.total_reviews} reviews)</Text>
              )}
            </View>
          </View>

          {/* Contact Info */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Contact Information</Text>
            <View style={styles.infoRow}>
              <Ionicons name="person" size={20} color="#8E8E93" />
              <Text style={styles.infoText}>{vendor.name}</Text>
            </View>
            <View style={styles.infoRow}>
              <Ionicons name="call" size={20} color="#8E8E93" />
              <Text style={styles.infoText}>{vendor.phone}</Text>
            </View>
            <View style={styles.infoRow}>
              <Ionicons name="location" size={20} color="#8E8E93" />
              <Text style={styles.infoText}>{vendor.shop_address}</Text>
            </View>
            <View style={styles.infoRow}>
              <Ionicons name="time" size={20} color="#8E8E93" />
              <Text style={styles.infoText}>
                {vendor.opening_time} - {vendor.closing_time}
              </Text>
            </View>
          </View>

          {/* Services */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Available Services</Text>
            {vendor.services && vendor.services.length > 0 ? (
              vendor.services.map((service) => (
                <View key={service._id} style={styles.serviceCard}>
                  <View style={styles.serviceInfo}>
                    <Text style={styles.serviceTitle}>{service.service_name}</Text>
                    {service.description && (
                      <Text style={styles.serviceDescription}>{service.description}</Text>
                    )}
                    <View style={styles.priceContainer}>
                      <Text style={styles.originalPrice}>₹{service.price}</Text>
                      <Text style={styles.discountedPrice}>
                        ₹{(service.price * 0.9).toFixed(0)}
                      </Text>
                      <View style={styles.discountBadge}>
                        <Text style={styles.discountText}>10% OFF</Text>
                      </View>
                    </View>
                  </View>
                  {service.is_available ? (
                    <TouchableOpacity
                      style={styles.bookButton}
                      onPress={() => handleBookService(service)}
                      disabled={bookingLoading === service._id}
                    >
                      {bookingLoading === service._id ? (
                        <ActivityIndicator size="small" color="#fff" />
                      ) : (
                        <Text style={styles.bookButtonText}>Book</Text>
                      )}
                    </TouchableOpacity>
                  ) : (
                    <View style={styles.unavailableButton}>
                      <Text style={styles.unavailableText}>Unavailable</Text>
                    </View>
                  )}
                </View>
              ))
            ) : (
              <Text style={styles.emptyText}>No services available</Text>
            )}
          </View>
        </ScrollView>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F2F2F7',
  },
  container: {
    flex: 1,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5EA',
  },
  backButton: {
    padding: 4,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#000',
  },
  content: {
    flex: 1,
  },
  vendorCard: {
    backgroundColor: '#fff',
    padding: 24,
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5EA',
  },
  vendorIconLarge: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: '#F2F2F7',
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  shopName: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#000',
    marginBottom: 8,
    textAlign: 'center',
  },
  ratingContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  rating: {
    fontSize: 16,
    fontWeight: '600',
    color: '#000',
    marginLeft: 4,
  },
  reviewCount: {
    fontSize: 14,
    color: '#8E8E93',
    marginLeft: 4,
  },
  section: {
    backgroundColor: '#fff',
    padding: 16,
    marginTop: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#000',
    marginBottom: 16,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
  },
  infoText: {
    fontSize: 16,
    color: '#000',
    marginLeft: 12,
    flex: 1,
  },
  serviceCard: {
    flexDirection: 'row',
    borderWidth: 1,
    borderColor: '#E5E5EA',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
  },
  serviceInfo: {
    flex: 1,
  },
  serviceTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#000',
    marginBottom: 4,
  },
  serviceDescription: {
    fontSize: 14,
    color: '#8E8E93',
    marginBottom: 8,
  },
  priceContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
  },
  originalPrice: {
    fontSize: 14,
    color: '#8E8E93',
    textDecorationLine: 'line-through',
    marginRight: 8,
  },
  discountedPrice: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#34C759',
    marginRight: 8,
  },
  discountBadge: {
    backgroundColor: '#FFB800',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 4,
  },
  discountText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#000',
  },
  bookButton: {
    backgroundColor: '#007AFF',
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 8,
    justifyContent: 'center',
    alignItems: 'center',
    minWidth: 80,
  },
  bookButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
  },
  unavailableButton: {
    backgroundColor: '#F2F2F7',
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: 8,
    justifyContent: 'center',
  },
  unavailableText: {
    color: '#8E8E93',
    fontSize: 12,
    fontWeight: '600',
  },
  emptyState: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  emptyText: {
    fontSize: 16,
    color: '#8E8E93',
    textAlign: 'center',
  },
});
