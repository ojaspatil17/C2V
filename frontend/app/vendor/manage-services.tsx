import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  TextInput,
  Alert,
  Modal,
} from 'react-native';
import { useRouter } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';
import { useAuth } from '../../context/AuthContext';
import { showMessage } from 'react-native-flash-message';

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Service {
  _id: string;
  name: string;
  category: string;
}

interface VendorService {
  _id: string;
  service_id: string;
  service_name: string;
  price: number;
  description: string;
  is_available: boolean;
}

export default function ManageServices() {
  const { token } = useAuth();
  const router = useRouter();
  const [availableServices, setAvailableServices] = useState<Service[]>([]);
  const [vendorServices, setVendorServices] = useState<VendorService[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [modalVisible, setModalVisible] = useState(false);
  const [selectedService, setSelectedService] = useState<Service | null>(null);
  const [price, setPrice] = useState('');
  const [description, setDescription] = useState('');
  const [addingService, setAddingService] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      // First get vendor shop
      const shopRes = await axios.get(`${EXPO_PUBLIC_BACKEND_URL}/api/vendors/my-shop`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!shopRes.data) {
        showMessage({
          message: 'Please register your shop first',
          type: 'warning',
        });
        router.replace('/vendor/register-shop');
        return;
      }

      const vendorId = shopRes.data._id;

      const [servicesRes, vendorServicesRes] = await Promise.all([
        axios.get(`${EXPO_PUBLIC_BACKEND_URL}/api/services`),
        axios.get(`${EXPO_PUBLIC_BACKEND_URL}/api/vendor-services/${vendorId}`),
      ]);

      setAvailableServices(servicesRes.data);
      setVendorServices(vendorServicesRes.data);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAddService = (service: Service) => {
    setSelectedService(service);
    setPrice('');
    setDescription('');
    setModalVisible(true);
  };

  const handleConfirmAdd = async () => {
    if (!selectedService || !price) {
      showMessage({
        message: 'Please enter a price',
        type: 'danger',
      });
      return;
    }

    setAddingService(true);
    try {
      await axios.post(
        `${EXPO_PUBLIC_BACKEND_URL}/api/vendor-services`,
        {
          service_id: selectedService._id,
          price: parseFloat(price),
          description: description,
          is_available: true,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      showMessage({
        message: 'Service added successfully!',
        type: 'success',
      });
      setModalVisible(false);
      loadData();
    } catch (error: any) {
      showMessage({
        message: 'Failed to add service',
        description: error.response?.data?.detail || 'Please try again',
        type: 'danger',
      });
    } finally {
      setAddingService(false);
    }
  };

  const handleToggleAvailability = async (service: VendorService) => {
    try {
      await axios.put(
        `${EXPO_PUBLIC_BACKEND_URL}/api/vendor-services/${service._id}`,
        {
          is_available: !service.is_available,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      showMessage({
        message: `Service ${!service.is_available ? 'enabled' : 'disabled'}`,
        type: 'success',
      });
      loadData();
    } catch (error) {
      showMessage({
        message: 'Failed to update service',
        type: 'danger',
      });
    }
  };

  const handleDeleteService = (service: VendorService) => {
    Alert.alert('Delete Service', 'Are you sure you want to remove this service?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          try {
            await axios.delete(`${EXPO_PUBLIC_BACKEND_URL}/api/vendor-services/${service._id}`, {
              headers: { Authorization: `Bearer ${token}` },
            });
            showMessage({
              message: 'Service removed successfully',
              type: 'success',
            });
            loadData();
          } catch (error) {
            showMessage({
              message: 'Failed to remove service',
              type: 'danger',
            });
          }
        },
      },
    ]);
  };

  // Filter out services already added
  const addedServiceIds = vendorServices.map((vs) => vs.service_id);
  const servicesNotAdded = availableServices.filter((s) => !addedServiceIds.includes(s._id));

  if (isLoading) {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#007AFF" />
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
          <Text style={styles.headerTitle}>Manage Services</Text>
          <View style={{ width: 24 }} />
        </View>

        <ScrollView style={styles.content}>
          {/* My Services */}
          <Text style={styles.sectionTitle}>My Services</Text>
          {vendorServices.length === 0 ? (
            <View style={styles.emptySection}>
              <Text style={styles.emptyText}>No services added yet</Text>
            </View>
          ) : (
            vendorServices.map((service) => (
              <View key={service._id} style={styles.serviceCard}>
                <View style={styles.serviceInfo}>
                  <Text style={styles.serviceName}>{service.service_name}</Text>
                  <Text style={styles.servicePrice}>₹{service.price}</Text>
                  {service.description && (
                    <Text style={styles.serviceDescription}>{service.description}</Text>
                  )}
                </View>
                <View style={styles.serviceActions}>
                  <TouchableOpacity
                    style={[
                      styles.availabilityButton,
                      { backgroundColor: service.is_available ? '#34C759' : '#8E8E93' },
                    ]}
                    onPress={() => handleToggleAvailability(service)}
                  >
                    <Ionicons
                      name={service.is_available ? 'checkmark-circle' : 'close-circle'}
                      size={20}
                      color="#fff"
                    />
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={styles.deleteButton}
                    onPress={() => handleDeleteService(service)}
                  >
                    <Ionicons name="trash-outline" size={20} color="#FF3B30" />
                  </TouchableOpacity>
                </View>
              </View>
            ))
          )}

          {/* Add More Services */}
          <Text style={styles.sectionTitle}>Add More Services</Text>
          {servicesNotAdded.length === 0 ? (
            <View style={styles.emptySection}>
              <Text style={styles.emptyText}>All services have been added</Text>
            </View>
          ) : (
            servicesNotAdded.map((service) => (
              <TouchableOpacity
                key={service._id}
                style={styles.addServiceCard}
                onPress={() => handleAddService(service)}
              >
                <Ionicons name="add-circle-outline" size={24} color="#007AFF" />
                <Text style={styles.addServiceName}>{service.name}</Text>
                <Ionicons name="chevron-forward" size={20} color="#C7C7CC" />
              </TouchableOpacity>
            ))
          )}
        </ScrollView>
      </View>

      {/* Add Service Modal */}
      <Modal visible={modalVisible} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <Text style={styles.modalTitle}>Add {selectedService?.name}</Text>

            <View style={styles.modalInputContainer}>
              <Text style={styles.modalLabel}>Price *</Text>
              <TextInput
                style={styles.modalInput}
                placeholder="Enter price"
                value={price}
                onChangeText={setPrice}
                keyboardType="decimal-pad"
              />
            </View>

            <View style={styles.modalInputContainer}>
              <Text style={styles.modalLabel}>Description (Optional)</Text>
              <TextInput
                style={[styles.modalInput, styles.textArea]}
                placeholder="Service description"
                value={description}
                onChangeText={setDescription}
                multiline
                numberOfLines={3}
              />
            </View>

            <View style={styles.modalActions}>
              <TouchableOpacity
                style={[styles.modalButton, styles.cancelButton]}
                onPress={() => setModalVisible(false)}
                disabled={addingService}
              >
                <Text style={styles.cancelButtonText}>Cancel</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modalButton, styles.confirmButton]}
                onPress={handleConfirmAdd}
                disabled={addingService}
              >
                {addingService ? (
                  <ActivityIndicator size="small" color="#fff" />
                ) : (
                  <Text style={styles.confirmButtonText}>Add Service</Text>
                )}
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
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
    padding: 16,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#000',
    marginBottom: 12,
    marginTop: 8,
  },
  emptySection: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 24,
    alignItems: 'center',
    marginBottom: 24,
  },
  emptyText: {
    fontSize: 14,
    color: '#8E8E93',
  },
  serviceCard: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#E5E5EA',
  },
  serviceInfo: {
    flex: 1,
  },
  serviceName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#000',
    marginBottom: 4,
  },
  servicePrice: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#34C759',
    marginBottom: 4,
  },
  serviceDescription: {
    fontSize: 14,
    color: '#8E8E93',
  },
  serviceActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  availabilityButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  deleteButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: '#FFE5E5',
    justifyContent: 'center',
    alignItems: 'center',
  },
  addServiceCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#E5E5EA',
  },
  addServiceName: {
    flex: 1,
    fontSize: 16,
    fontWeight: '500',
    color: '#000',
    marginLeft: 12,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  modalContent: {
    backgroundColor: '#fff',
    borderRadius: 16,
    padding: 24,
    width: '100%',
    maxWidth: 400,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#000',
    marginBottom: 20,
  },
  modalInputContainer: {
    marginBottom: 16,
  },
  modalLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#000',
    marginBottom: 8,
  },
  modalInput: {
    borderWidth: 1,
    borderColor: '#E5E5EA',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    backgroundColor: '#F9F9F9',
  },
  textArea: {
    minHeight: 80,
    textAlignVertical: 'top',
  },
  modalActions: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 8,
  },
  modalButton: {
    flex: 1,
    padding: 14,
    borderRadius: 8,
    alignItems: 'center',
  },
  cancelButton: {
    backgroundColor: '#F2F2F7',
  },
  confirmButton: {
    backgroundColor: '#007AFF',
  },
  cancelButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#000',
  },
  confirmButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
});
