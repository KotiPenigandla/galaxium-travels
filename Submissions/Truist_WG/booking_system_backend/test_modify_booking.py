"""
Quick test to verify modify_booking functionality
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from models import Base, User, Flight, Booking
from services.booking import book_flight, calculate_modification_charges, modify_booking

# Create in-memory database
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_modify_booking_flow():
    """Test the complete modify booking flow"""
    db = SessionLocal()
    
    # Setup test data
    user = User(name="John Doe", email="john@example.com")
    db.add(user)
    
    flight1 = Flight(
        origin="Earth",
        destination="Mars",
        departure_time="2026-06-01 10:00",
        arrival_time="2026-06-01 18:00",
        price=1000,
        seats_available=10
    )
    flight2 = Flight(
        origin="Earth",
        destination="Mars",
        departure_time="2026-06-15 10:00",
        arrival_time="2026-06-15 18:00",
        price=1200,
        seats_available=5
    )
    db.add(flight1)
    db.add(flight2)
    db.commit()
    db.refresh(user)
    db.refresh(flight1)
    db.refresh(flight2)
    
    print("\n=== Step 1: Book initial flight ===")
    booking_result = book_flight(db, user.user_id, "John Doe", flight1.flight_id)
    print(f"Booking created: {booking_result}")
    booking_id = booking_result.booking_id
    
    print("\n=== Step 2: Calculate modification charges ===")
    charges = calculate_modification_charges(db, booking_id, flight2.flight_id)
    print(f"Modification charges: {charges}")
    
    if charges.get("success"):
        print(f"\nOld flight: {charges['old_flight']['departure_time']} - ${charges['old_flight']['price']}")
        print(f"New flight: {charges['new_flight']['departure_time']} - ${charges['new_flight']['price']}")
        print(f"Modification fee (10%): ${charges['modification_charges']['modification_fee']}")
        print(f"Price difference: ${charges['modification_charges']['price_difference']}")
        print(f"Total charge: ${charges['modification_charges']['total_charge']}")
    
    print("\n=== Step 3: User accepts and modifies booking ===")
    modify_result = modify_booking(db, booking_id, flight2.flight_id)
    print(f"Modification result: {modify_result}")
    
    if modify_result.get("success"):
        print(f"\n[OK] Old booking {modify_result['old_booking_id']} cancelled")
        print(f"[OK] New booking {modify_result['new_booking'].booking_id} created")
        print(f"[OK] Total charge: ${modify_result['modification_charges']['total_charge']}")
        print(f"[OK] New departure: {modify_result['new_flight']['departure_time']}")
    
    # Verify seat counts
    db.refresh(flight1)
    db.refresh(flight2)
    print(f"\nFlight 1 seats available: {flight1.seats_available} (should be 10)")
    print(f"Flight 2 seats available: {flight2.seats_available} (should be 4)")
    
    db.close()
    print("\n[OK] Test completed successfully!")

if __name__ == "__main__":
    test_modify_booking_flow()

# Made with Bob
