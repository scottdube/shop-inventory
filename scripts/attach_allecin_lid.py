"""Attach the ALLECIN 24-value electrolytic lid image (Scott, 2026-12-23) to the SLN kit location 870.
It is the listing's picture, so it proves the lid's values, not what is in our box. All 24 values,
voltages, body sizes and the 10 pcs match the rows from explode_allecin_sln.py.

    itq push <jpg> /tmp/allecin_24v_lid.jpg ; itq run scripts/attach_allecin_lid.py
"""
import os, sys, django
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "InvenTree.settings")
django.setup()
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from common.models import Attachment
from stock.models import StockLocation
loc = StockLocation.objects.get(pk=870)
assert loc.pathstring.startswith("SLN/") and loc.name == "Kit - ALLECIN 24-Value Electrolytic", loc.pathstring
if Attachment.objects.filter(model_type="stocklocation", model_id=870).exists():
    print("already attached"); sys.exit(0)
data = open("/tmp/allecin_24v_lid.jpg", "rb").read()
a = Attachment(model_type="stocklocation", model_id=870, upload_user=get_user_model().objects.filter(is_superuser=True).order_by("pk").first(),
               comment="Lid of the ALLECIN 240pcs kit, listing image from Scott 2026-12-23. Values, not a count of our box.")
a.attachment.save("allecin_24v_lid.jpg", ContentFile(data), save=False)
a.save()
a = Attachment.objects.get(pk=a.pk)
print("attached", a.pk, a.attachment.name, a.attachment.size == len(data), a.comment)
