import { useState, useEffect } from 'react';
import { Modal, Button, LoadingSpinner } from '../common';
import type { Flight, Booking } from '../../types';
import { formatDate, formatCurrency } from '../../utils/formatters';
import { Plane, ArrowRight, DollarSign, AlertCircle } from 'lucide-react';
import { motion } from 'framer-motion';
import { calculateModificationCharges } from '../../services/api';
import toast from 'react-hot-toast';

interface ModifyBookingModalProps {
  isOpen: boolean;
  onClose: () => void;
  booking: Booking;
  currentFlight: Flight;
  availableFlights: Flight[];
  onConfirmModify: (newFlightId: number) => void;
  modificationCharges: any;
  isCalculating: boolean;
  isModifying: boolean;
}

export const ModifyBookingModal = ({
  isOpen,
  onClose,
  booking,
  currentFlight,
  availableFlights,
  onConfirmModify,
  modificationCharges: externalCharges,
  isCalculating: externalIsCalculating,
  isModifying,
}: ModifyBookingModalProps) => {
  const [selectedFlightId, setSelectedFlightId] = useState<number | null>(null);
  const [localCharges, setLocalCharges] = useState<any>(null);
  const [isCalculating, setIsCalculating] = useState(false);

  // Use local charges or external charges
  const modificationCharges = localCharges || externalCharges;

  // Filter out current flight and cancelled flights
  const selectableFlights = availableFlights.filter(
    (f) => f.flight_id !== currentFlight.flight_id && f.seats_available > 0
  );

  const selectedFlight = selectableFlights.find((f) => f.flight_id === selectedFlightId);

  // Auto-calculate charges when flight is selected
  useEffect(() => {
    if (selectedFlightId && isOpen) {
      const fetchCharges = async () => {
        setIsCalculating(true);
        try {
          const charges = await calculateModificationCharges(booking.booking_id, selectedFlightId);
          setLocalCharges(charges);
        } catch (error: any) {
          toast.error('Failed to calculate charges');
          setLocalCharges(null);
        } finally {
          setIsCalculating(false);
        }
      };
      fetchCharges();
    }
  }, [selectedFlightId, booking.booking_id, isOpen]);

  // Reset when modal closes
  useEffect(() => {
    if (!isOpen) {
      setSelectedFlightId(null);
      setLocalCharges(null);
    }
  }, [isOpen]);

  const handleFlightSelect = (flightId: number) => {
    setSelectedFlightId(flightId);
    setLocalCharges(null); // Reset charges when selecting new flight
  };

  const handleConfirm = () => {
    if (selectedFlightId) {
      onConfirmModify(selectedFlightId);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Modify Booking" size="lg">
      <div className="space-y-6">
        {/* Current Flight */}
        <div>
          <h3 className="text-sm font-semibold text-star-white/60 mb-3">Current Flight</h3>
          <div className="glass-card p-4 border border-white/10">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-lg font-bold text-star-white">
                  {currentFlight.origin} → {currentFlight.destination}
                </p>
                <p className="text-sm text-star-white/60 mt-1">
                  {formatDate(currentFlight.departure_time)}
                </p>
              </div>
              <p className="text-xl font-bold text-star-white">
                {formatCurrency(currentFlight.price)}
              </p>
            </div>
          </div>
        </div>

        {/* Select New Flight */}
        <div>
          <h3 className="text-sm font-semibold text-star-white/60 mb-3">
            Select New Flight
          </h3>
          {selectableFlights.length === 0 ? (
            <div className="glass-card p-6 text-center">
              <AlertCircle className="mx-auto mb-2 text-star-white/50" size={32} />
              <p className="text-star-white/70">No alternative flights available</p>
            </div>
          ) : (
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {selectableFlights.map((flight) => (
                <motion.button
                  key={flight.flight_id}
                  onClick={() => handleFlightSelect(flight.flight_id)}
                  className={`w-full glass-card p-4 text-left transition-all ${
                    selectedFlightId === flight.flight_id
                      ? 'border-2 border-alien-green'
                      : 'border border-white/10 hover:border-white/30'
                  }`}
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.99 }}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <Plane size={16} className="text-star-white/60" />
                        <p className="font-bold text-star-white">
                          {flight.origin} → {flight.destination}
                        </p>
                      </div>
                      <p className="text-sm text-star-white/60">
                        {formatDate(flight.departure_time)}
                      </p>
                      <p className="text-xs text-star-white/50 mt-1">
                        {flight.seats_available} seats available
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-bold text-star-white">
                        {formatCurrency(flight.price)}
                      </p>
                      {flight.price !== currentFlight.price && (
                        <p className={`text-xs ${
                          flight.price > currentFlight.price
                            ? 'text-red-400'
                            : 'text-alien-green'
                        }`}>
                          {flight.price > currentFlight.price ? '+' : ''}
                          {formatCurrency(flight.price - currentFlight.price)}
                        </p>
                      )}
                    </div>
                  </div>
                </motion.button>
              ))}
            </div>
          )}
        </div>

        {/* Modification Charges */}
        {selectedFlight && modificationCharges && !isCalculating && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card p-4 border border-alien-green/30 bg-alien-green/5"
          >
            <h3 className="text-sm font-semibold text-star-white mb-3 flex items-center gap-2">
              <DollarSign size={16} />
              Modification Charges
            </h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-star-white/70">Modification Fee (10%)</span>
                <span className="text-star-white font-medium">
                  {formatCurrency(modificationCharges.modification_charges?.modification_fee || 0)}
                </span>
              </div>
              {modificationCharges.modification_charges?.price_difference > 0 && (
                <div className="flex justify-between">
                  <span className="text-star-white/70">Price Difference</span>
                  <span className="text-star-white font-medium">
                    {formatCurrency(modificationCharges.modification_charges.price_difference)}
                  </span>
                </div>
              )}
              <div className="flex justify-between pt-2 border-t border-white/10">
                <span className="text-star-white font-semibold">Total Charge</span>
                <span className="text-alien-green font-bold text-lg">
                  {formatCurrency(modificationCharges.modification_charges?.total_charge || 0)}
                </span>
              </div>
            </div>
          </motion.div>
        )}

        {isCalculating && (
          <div className="flex justify-center py-4">
            <LoadingSpinner size="sm" text="Calculating charges..." />
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 pt-4 border-t border-white/10">
          <Button
            variant="secondary"
            onClick={onClose}
            className="flex-1"
            disabled={isModifying}
          >
            Cancel
          </Button>
          <Button
            onClick={handleConfirm}
            className="flex-1"
            disabled={!selectedFlightId || !modificationCharges || isCalculating}
            isLoading={isModifying}
          >
            Confirm Modification
          </Button>
        </div>
      </div>
    </Modal>
  );
};

// Made with Bob
