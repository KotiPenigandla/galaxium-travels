from sqlalchemy.orm import Session
from datetime import datetime
from models import User, Flight, Booking
from schemas import BookingOut, ErrorResponse


def book_flight(db: Session, user_id: int, name: str, flight_id: int) -> BookingOut | ErrorResponse:
    """Book a seat on a specific flight for a user."""
    # Check flight exists
    flight = db.query(Flight).filter(Flight.flight_id == flight_id).first()
    if not flight:
        return ErrorResponse(
            error="Flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details=f"The specified flight_id {flight_id} does not exist in our system. Please check the flight_id or use list_flights to see available flights."
        )

    # Check seats available
    if flight.seats_available < 1:
        return ErrorResponse(
            error="No seats available",
            error_code="NO_SEATS_AVAILABLE",
            details="The flight is fully booked. Please check other flights or try again later if seats become available."
        )

    # Check user exists and name matches
    user = db.query(User).filter(User.user_id == user_id, User.name == name).first()
    if not user:
        existing_user = db.query(User).filter(User.user_id == user_id).first()
        if existing_user:
            return ErrorResponse(
                error="Name mismatch",
                error_code="NAME_MISMATCH",
                details=f"User ID {user_id} exists but the name '{name}' does not match the registered name '{existing_user.name}'. Please verify the user's name or use the correct name for this user ID."
            )
        else:
            return ErrorResponse(
                error="User not found",
                error_code="USER_NOT_FOUND",
                details=f"User with ID {user_id} is not registered in our system. The user might need to register first, or you may need to check if the user_id is correct."
            )

    # Create booking
    flight.seats_available -= 1
    new_booking = Booking(
        user_id=user_id,
        flight_id=flight_id,
        status="booked",
        booking_time=datetime.utcnow().isoformat()
    )
    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)
    return BookingOut.model_validate(new_booking)


def cancel_booking(db: Session, booking_id: int) -> BookingOut | ErrorResponse:
    """Cancel an existing booking by its booking_id."""
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        return ErrorResponse(
            error="Booking not found",
            error_code="BOOKING_NOT_FOUND",
            details=f"Booking with ID {booking_id} not found. The booking may have been deleted or the booking_id may be incorrect. Please verify the booking_id or check if the booking exists."
        )

    if booking.status == "cancelled":
        return ErrorResponse(
            error="Booking already cancelled",
            error_code="ALREADY_CANCELLED",
            details=f"Booking {booking_id} is already cancelled and cannot be cancelled again. The booking status is currently '{booking.status}'. If you need to make changes, please contact support."
        )

    # Restore seat
    flight = db.query(Flight).filter(Flight.flight_id == booking.flight_id).first()
    if flight:
        flight.seats_available += 1

    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return BookingOut.model_validate(booking)

def calculate_modification_charges(db: Session, booking_id: int, new_flight_id: int) -> dict | ErrorResponse:
    """
    Calculate modification charges for changing a booking to a different flight/date.
    Shows the user the charges before they confirm the modification.
    """
    # Check if booking exists
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        return ErrorResponse(
            error="Booking not found",
            error_code="BOOKING_NOT_FOUND",
            details=f"Booking with ID {booking_id} not found."
        )
    
    # Check if booking is already cancelled
    if booking.status == "cancelled":
        return ErrorResponse(
            error="Cannot modify cancelled booking",
            error_code="BOOKING_CANCELLED",
            details=f"Booking {booking_id} is cancelled and cannot be modified."
        )
    
    # Get old flight details
    old_flight = db.query(Flight).filter(Flight.flight_id == booking.flight_id).first()
    if not old_flight:
        return ErrorResponse(
            error="Original flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details="The original flight for this booking no longer exists."
        )
    
    # Check if new flight exists
    new_flight = db.query(Flight).filter(Flight.flight_id == new_flight_id).first()
    if not new_flight:
        return ErrorResponse(
            error="New flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details=f"Flight {new_flight_id} does not exist. Please check the flight_id."
        )
    
    # Check if new flight has available seats
    if new_flight.seats_available < 1:
        return ErrorResponse(
            error="No seats available",
            error_code="NO_SEATS_AVAILABLE",
            details="The new flight is fully booked. Please choose another flight."
        )
    
    # Check if trying to modify to the same flight
    if booking.flight_id == new_flight_id:
        return ErrorResponse(
            error="Same flight selected",
            error_code="SAME_FLIGHT",
            details=f"The booking is already for flight {new_flight_id}."
        )
    
    # Calculate modification charges
    modification_fee_percentage = 0.10  # 10% of new ticket price
    modification_fee = int(new_flight.price * modification_fee_percentage)
    
    # Calculate price difference (only if new ticket is more expensive)
    price_difference = max(0, new_flight.price - old_flight.price)
    
    # Total modification charge
    total_modification_charge = modification_fee + price_difference
    
    # Return charge details for user confirmation
    return {
        "success": True,
        "booking_id": booking_id,
        "old_flight": {
            "flight_id": old_flight.flight_id,
            "origin": old_flight.origin,
            "destination": old_flight.destination,
            "departure_time": old_flight.departure_time,
            "price": old_flight.price
        },
        "new_flight": {
            "flight_id": new_flight.flight_id,
            "origin": new_flight.origin,
            "destination": new_flight.destination,
            "departure_time": new_flight.departure_time,
            "price": new_flight.price
        },
        "modification_charges": {
            "modification_fee": modification_fee,
            "modification_fee_percentage": "10%",
            "price_difference": price_difference,
            "total_charge": total_modification_charge
        },
        "message": f"Total modification charge will be ${total_modification_charge}. Please confirm to proceed with the modification."
    }


def modify_booking(db: Session, booking_id: int, new_flight_id: int) -> dict | ErrorResponse:
    """
    Modify an existing booking to a different flight/date after user accepts the charges.
    This function should be called after calculate_modification_charges and user confirmation.
    """
    # Check if booking exists
    booking = db.query(Booking).filter(Booking.booking_id == booking_id).first()
    if not booking:
        return ErrorResponse(
            error="Booking not found",
            error_code="BOOKING_NOT_FOUND",
            details=f"Booking with ID {booking_id} not found."
        )
    
    # Check if booking is already cancelled
    if booking.status == "cancelled":
        return ErrorResponse(
            error="Cannot modify cancelled booking",
            error_code="BOOKING_CANCELLED",
            details=f"Booking {booking_id} is cancelled and cannot be modified."
        )
    
    # Get old flight details
    old_flight = db.query(Flight).filter(Flight.flight_id == booking.flight_id).first()
    if not old_flight:
        return ErrorResponse(
            error="Original flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details="The original flight for this booking no longer exists."
        )
    
    # Check if new flight exists
    new_flight = db.query(Flight).filter(Flight.flight_id == new_flight_id).first()
    if not new_flight:
        return ErrorResponse(
            error="New flight not found",
            error_code="FLIGHT_NOT_FOUND",
            details=f"Flight {new_flight_id} does not exist."
        )
    
    # Check if new flight has available seats
    if new_flight.seats_available < 1:
        return ErrorResponse(
            error="No seats available",
            error_code="NO_SEATS_AVAILABLE",
            details="The new flight is fully booked."
        )
    
    # Check if trying to modify to the same flight
    if booking.flight_id == new_flight_id:
        return ErrorResponse(
            error="Same flight selected",
            error_code="SAME_FLIGHT",
            details=f"The booking is already for flight {new_flight_id}."
        )
    
    # Calculate modification charges for record
    modification_fee = int(new_flight.price * 0.10)
    price_difference = max(0, new_flight.price - old_flight.price)
    total_modification_charge = modification_fee + price_difference
    
    # Cancel old booking - restore seat to old flight
    old_flight.seats_available += 1
    booking.status = "cancelled"
    
    # Create new booking for the new flight
    new_flight.seats_available -= 1
    new_booking = Booking(
        user_id=booking.user_id,
        flight_id=new_flight_id,
        status="booked",
        booking_time=datetime.utcnow().isoformat()
    )
    db.add(new_booking)
    
    # Commit all changes to database
    db.commit()
    db.refresh(new_booking)
    
    # Return detailed modification information
    return {
        "success": True,
        "old_booking_id": booking_id,
        "new_booking": BookingOut.model_validate(new_booking),
        "modification_charges": {
            "modification_fee": modification_fee,
            "price_difference": price_difference,
            "total_charge": total_modification_charge
        },
        "old_flight": {
            "flight_id": old_flight.flight_id,
            "origin": old_flight.origin,
            "destination": old_flight.destination,
            "departure_time": old_flight.departure_time
        },
        "new_flight": {
            "flight_id": new_flight.flight_id,
            "origin": new_flight.origin,
            "destination": new_flight.destination,
            "departure_time": new_flight.departure_time
        },
        "message": f"Booking successfully modified! Old booking {booking_id} cancelled. New booking {new_booking.booking_id} created. Total charge: ${total_modification_charge}"
    }



def get_bookings(db: Session, user_id: int) -> list[BookingOut]:
    """Retrieve all bookings for a specific user."""
    bookings = db.query(Booking).filter(Booking.user_id == user_id).all()
    return [BookingOut.model_validate(b) for b in bookings]
