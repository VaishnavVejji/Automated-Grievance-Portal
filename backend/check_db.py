from database import complaints_col
col = complaints_col()
docs = list(col.find({}, {"_id": 0}))
print(f"Total complaints in MongoDB: {len(docs)}")
for d in docs:
    print(f"  ID={d['id']} | {d['category']} | {d['department']} | status={d['status']} | img={d.get('image_url')} | voice={d.get('voice_url')}")
