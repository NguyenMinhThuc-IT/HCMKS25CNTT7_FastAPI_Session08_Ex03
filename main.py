from typing import Optional
from fastapi import FastAPI, HTTPException, status, Query, Response
from pydantic import BaseModel, Field

app = FastAPI()

class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0)
    status: str = Field(default="AVAILABLE")

class DeskUpdate(BaseModel):
    desk_number: Optional[str] = None
    zone: Optional[str] = None
    price_per_day: Optional[float] = Field(None, gt=0)
    status: Optional[str] = None

class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: str
    payment_status: str

desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]

@app.post("/desks", status_code=status.HTTP_201_CREATED)
def create_desk(desk_in: DeskCreate):
    if desk_in.status not in ["AVAILABLE", "UNAVAILABLE", "MAINTENANCE"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        
    if any(d["desk_number"].lower() == desk_in.desk_number.lower() for d in desks):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Desk number already exists")
        
    new_id = desks[-1]["id"] + 1 if desks else 1
    new_desk = {
        "id": new_id,
        "desk_number": desk_in.desk_number,
        "zone": desk_in.zone,
        "price_per_day": desk_in.price_per_day,
        "status": desk_in.status
    }
    desks.append(new_desk)
    return {"message": "Desk created successfully", "data": new_desk}

@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None, gt=0),
    status: Optional[str] = Query(None)
):
    result = []
    for d in desks:
        match = True
        if zone_keyword:
            if zone_keyword.lower() not in d["zone"].lower():
                match = False
        if max_price is not None and d["price_per_day"] > max_price:
            match = False
        if status and d["status"] != status:
            match = False
        if match:
            result.append(d)
    return result

@app.get("/desks/{desk_id}")
def get_desk_by_id(desk_id: int):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
    return desk

@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, desk_in: DeskUpdate):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
        
    if desk_in.status and desk_in.status not in ["AVAILABLE", "UNAVAILABLE", "MAINTENANCE"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        
    if desk_in.desk_number is not None:
        if any(d["desk_number"].lower() == desk_in.desk_number.lower() and d["id"] != desk_id for d in desks):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Desk number already exists")
        desk["desk_number"] = desk_in.desk_number
        
    if desk_in.zone is not None:
        desk["zone"] = desk_in.zone
    if desk_in.price_per_day is not None:
        desk["price_per_day"] = desk_in.price_per_day
    if desk_in.status is not None:
        desk["status"] = desk_in.status
        
    return {"message": "Desk updated successfully", "data": desk}

@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    desk = next((d for d in desks if d["id"] == desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk not found")
        
    for i in range(len(desks)):
        if desks[i]["id"] == desk_id:
            desks.pop(i)
            break
            
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(booking_in: BookingCreate):
    if booking_in.payment_status not in ["PENDING", "PAID", "CANCELLED"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payment status")
        
    desk = next((d for d in desks if d["id"] == booking_in.desk_id), None)
    if not desk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Desk assigned does not exist.")
        
    if desk["status"] != "AVAILABLE":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Desk is not available for booking")
        
    is_conflict = any(
        b["desk_id"] == booking_in.desk_id and 
        b["booking_date"] == booking_in.booking_date 
        for b in bookings
    )
    if is_conflict:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This desk is already booked for the selected date")
        
    new_id = bookings[-1]["id"] + 1 if bookings else 1
    new_booking = {
        "id": new_id,
        "desk_id": booking_in.desk_id,
        "customer_name": booking_in.customer_name,
        "booking_date": booking_in.booking_date,
        "payment_status": booking_in.payment_status
    }
    bookings.append(new_booking)
    return {"message": "Booking created successfully", "data": new_booking}

@app.get("/bookings")
def get_all_bookings():
    return bookings