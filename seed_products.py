import os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from dotenv import load_dotenv
from database import db
load_dotenv()
products = [
 ("Temple Necklace","Necklaces","Traditional temple-inspired bridal necklace.",45999,"https://images.unsplash.com/photo-1617038220319-276d3cfab638"),
 ("Lakshmi Haram","Necklaces","Classic long haram for wedding occasions.",68999,"https://images.unsplash.com/photo-1611652022419-a9419f74343d"),
 ("Gold Jhumka","Earrings","Traditional jhumka-style earrings.",12999,"https://images.unsplash.com/photo-1630019852942-f89202989a59"),
 ("Antique Bangles","Bangles","Antique-finish traditional bangles.",24999,"https://images.unsplash.com/photo-1611591437281-460bfbe1220a"),
 ("Manga Malai","Necklaces","Mango motif necklace inspired by South Indian designs.",52999,"https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f"),
 ("Bridal Vaddanam","Waist Belts","Traditional bridal waist belt design.",79999,"https://images.unsplash.com/photo-1611652022419-a9419f74343d"),
]
for name, category, description, price, image in products:
    item = {"product_id": str(uuid.uuid4()), "name": name, "category": category,
            "description": description, "price": price, "image_url": image, "active": True}
    db.put("Products", item)
print("Sample products added.")
