"""
Coat of Arms (CoA) Manager
Manages CK3 coat of arms galleries, stored in coa_data/coats_of_arms.json.

File format: a list of galleries. Each gallery has a list "coats_of_arms".
Each CoA is identified by its "id" (a name, unique within its gallery).
"""

import json
import logging
import os
import re
import shutil
import time
from typing import Dict, List, Optional, Any

from PIL import Image

from utils.file_utils import atomic_write_json

from paths import DEFAULT_DB_DIR

logger = logging.getLogger(__name__)


class CoAManager:
    """Manages coat of arms galleries and data."""

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Make a CoA id safe to use as a file name."""
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', name).replace(' ', '_').strip('. ')
        return sanitized[:100] or 'coa'

    def __init__(self, data_dir: str = "coa_data", base_dir: str = None, db_name: str = "Default"):
        """
        Initialize CoA manager.

        Args:
            data_dir: Directory for CoA data storage (relative to database folder)
            base_dir: Base directory for all databases
            db_name: Database name
        """
        self.base_dir = base_dir or str(DEFAULT_DB_DIR)
        self.db_name = db_name
        self.db_folder = os.path.join(base_dir, f"Database_{db_name}")
        self.data_dir = os.path.join(self.db_folder, data_dir)
        self.data_file = os.path.join(self.data_dir, "coats_of_arms.json")
        self.images_dir = os.path.join(self.data_dir, "images")

        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.images_dir, exist_ok=True)

        self.galleries = self._load_galleries()

    @staticmethod
    def _default_galleries() -> List[Dict[str, Any]]:
        return [{"name": "Default", "description": "", "coats_of_arms": []}]

    def _load_galleries(self) -> List[Dict[str, Any]]:
        """
        Load galleries from JSON file.

        A file holding a single gallery object (instead of a list) is accepted.
        An unreadable file is renamed to a backup so it is not overwritten.
        """
        if not os.path.exists(self.data_file):
            return self._default_galleries()

        try:
            with open(self.data_file, 'r', encoding='utf-8-sig') as f:
                data = json.load(f)
            if isinstance(data, dict):
                data = [data]
            if not isinstance(data, list) or not all(isinstance(g, dict) for g in data):
                raise ValueError("coats_of_arms.json must contain a gallery or a list of galleries")
            for gallery in data:
                gallery.setdefault("name", "Default")
                gallery.setdefault("coats_of_arms", [])
            return data
        except (ValueError, OSError) as e:
            stamp = time.strftime("%Y%m%d_%H%M%S")
            backup = os.path.join(self.data_dir, f"coats_of_arms.corrupt-{stamp}.json")
            try:
                os.replace(self.data_file, backup)
                logger.error(f"Corrupt CoA file moved to {backup}: {e}")
            except OSError:
                logger.error(f"Corrupt CoA file could not be moved: {e}")
            return self._default_galleries()

    def save_galleries(self) -> None:
        """Save galleries to JSON file."""
        try:
            logger.info(f"Saving CoA galleries to {self.data_file}")
            atomic_write_json(self.data_file, self.galleries)
            logger.info(f"Successfully saved {len(self.galleries)} CoA galleries")
        except Exception as e:
            logger.error(f"Error saving CoA galleries to {self.data_file}: {str(e)}", exc_info=True)
            raise

    def save_gallery(self, name: str, gallery_data: Dict) -> bool:
        """Save the galleries (kept for compatibility; gallery_data must already be in self.galleries)."""
        self.save_galleries()
        return True

    def reload_from_disk(self) -> None:
        """Reload galleries data from disk."""
        self.galleries = self._load_galleries()

    def get_gallery_names(self) -> List[str]:
        """Get list of all gallery names."""
        return [g["name"] for g in self.galleries]

    def get_gallery(self, name: str) -> Optional[Dict[str, Any]]:
        """Get a gallery by name."""
        for gallery in self.galleries:
            if gallery["name"] == name:
                return gallery
        return None

    def load_gallery(self, name: str) -> Optional[Dict]:
        """Load a gallery by name (same as get_gallery)."""
        return self.get_gallery(name)

    def create_gallery(self, name: str, description: str = "") -> bool:
        """Create a new CoA gallery. Returns False if the name already exists."""
        if not name or self.get_gallery(name) is not None:
            return False
        self.galleries.append({
            "name": name,
            "description": description,
            "coats_of_arms": [],
            "created": time.time(),
            "modified": time.time()
        })
        self.save_galleries()
        return True

    def rename_gallery(self, old_name: str, new_name: str) -> bool:
        """Rename a gallery. Returns False if the new name is empty or taken."""
        if not new_name or self.get_gallery(new_name) is not None:
            return False
        gallery = self.get_gallery(old_name)
        if gallery is None:
            return False
        gallery["name"] = new_name
        gallery["modified"] = time.time()
        self.save_galleries()
        return True

    def delete_gallery(self, name: str) -> bool:
        """Delete a gallery and its CoA images. The last gallery cannot be deleted."""
        if len(self.galleries) <= 1:
            return False
        gallery = self.get_gallery(name)
        if gallery is None:
            return False
        for coa in gallery["coats_of_arms"]:
            self._remove_image(coa["id"])
        self.galleries.remove(gallery)
        self.save_galleries()
        return True

    # Image helpers

    def get_image_file(self, coa_id: str) -> str:
        """Get path to CoA image file."""
        base = os.path.join(self.images_dir, self._sanitize_filename(coa_id))
        webp, png = base + ".webp", base + ".png"
        # Older CoA portraits are PNG; use them if no WebP exists yet
        return png if not os.path.exists(webp) and os.path.exists(png) else webp

    def _remove_image(self, coa_id: str) -> None:
        path = self.get_image_file(coa_id)
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError as e:
                logger.warning(f"Failed to delete CoA image {path}: {str(e)}")

    def _all_ids(self) -> set:
        return {coa["id"] for g in self.galleries for coa in g["coats_of_arms"]}

    def _is_id_free(self, coa_id: str, gallery: Dict) -> bool:
        """
        A CoA id must be unique in the whole database, because images are
        stored by id. Two ids that give the same file name also clash.
        """
        target_file = self._sanitize_filename(coa_id).lower()
        for g in self.galleries + [gallery]:
            for coa in g["coats_of_arms"]:
                if self._sanitize_filename(coa["id"]).lower() == target_file:
                    return False
        return True

    # CoA operations

    def add_coa(self, gallery_name: str, coa_id: str, coa_code: str,
                tags: List[str] = None, image_path: str = None) -> bool:
        """
        Add a coat of arms to a gallery.

        Args:
            gallery_name: Gallery name
            coa_id: Unique name for the CoA inside the gallery
            coa_code: CK3 coat of arms code
            tags: Optional tags
            image_path: Optional image file

        Returns:
            True if added successfully
        """
        gallery = self.get_gallery(gallery_name)
        if gallery is None or not coa_id.strip():
            return False
        coa_id = coa_id.strip()
        if not self._is_id_free(coa_id, gallery):
            logger.warning(f"CoA '{coa_id}' already exists in '{gallery_name}'")
            return False

        coa = {
            "id": coa_id,
            "code": coa_code or "",
            "tags": tags or [],
            "has_image": False,
            "created": time.time(),
            "modified": time.time()
        }
        if image_path and os.path.exists(image_path):
            coa["has_image"] = self._save_image(image_path, coa_id)

        gallery["coats_of_arms"].append(coa)
        gallery["modified"] = time.time()
        self.save_galleries()
        return True

    def _save_image(self, src_path: str, coa_id: str) -> bool:
        try:
            with Image.open(src_path) as image:
                image.save(self.get_image_file(coa_id))
            return True
        except Exception as e:
            logger.warning(f"Failed to save CoA image for '{coa_id}': {str(e)}")
            return False

    def update_coa(self, gallery_name: str, coa_id: str, coa_code: str = None,
                   tags: List[str] = None, has_image: bool = None) -> bool:
        """
        Update a coat of arms (code, tags, image flag).

        The image itself is written with get_image_file(); set has_image=True after writing it.
        """
        gallery = self.get_gallery(gallery_name)
        if gallery is None:
            return False
        for coa in gallery["coats_of_arms"]:
            if coa["id"] == coa_id:
                if coa_code is not None:
                    coa["code"] = coa_code
                if tags is not None:
                    coa["tags"] = tags
                if has_image is not None:
                    coa["has_image"] = has_image
                coa["modified"] = time.time()
                gallery["modified"] = time.time()
                self.save_galleries()
                return True
        return False

    def delete_coa(self, gallery_name: str, coa_id: str) -> bool:
        """Delete a coat of arms and its image."""
        gallery = self.get_gallery(gallery_name)
        if gallery is None:
            return False
        remaining = [c for c in gallery["coats_of_arms"] if c["id"] != coa_id]
        if len(remaining) == len(gallery["coats_of_arms"]):
            return False
        gallery["coats_of_arms"] = remaining
        gallery["modified"] = time.time()
        self._remove_image(coa_id)
        self.save_galleries()
        return True

    def rename_coa(self, gallery_name: str, old_id: str, new_id: str) -> bool:
        """
        Rename a CoA (its id and its image file).
        
        Returns False if the CoA does not exist or the new name is empty or already used.
        """
        gallery = self.get_gallery(gallery_name)
        new_id = (new_id or "").strip()
        if gallery is None or not new_id:
            return False
        coa = next((c for c in gallery["coats_of_arms"] if c["id"] == old_id), None)
        if coa is None:
            return False
        if new_id == old_id:
            return True
        
        target_file = self._sanitize_filename(new_id).lower()
        for g in self.galleries:
            for other in g["coats_of_arms"]:
                if other is not coa and self._sanitize_filename(other["id"]).lower() == target_file:
                    return False
        
        old_image = self.get_image_file(old_id)
        new_image = self.get_image_file(new_id)
        if coa.get("has_image") and os.path.exists(old_image):
            try:
                os.replace(old_image, new_image)
            except OSError as e:
                logger.error(f"Could not rename CoA image: {e}")
                return False
        
        coa["id"] = new_id
        coa["modified"] = time.time()
        gallery["modified"] = time.time()
        self.save_galleries()
        return True
    
    def get_coa(self, gallery_name: str, coa_id: str) -> Optional[Dict]:
        """Get a specific coat of arms, or None."""
        gallery = self.get_gallery(gallery_name)
        if gallery is None:
            return None
        return next((c for c in gallery["coats_of_arms"] if c["id"] == coa_id), None)

    def move_coa_to(self, coa_id: str, gallery_name: str, target: "CoAManager") -> bool:
        """
        Move a CoA (data and image) to a gallery of another database.

        Returns False if the CoA does not exist or the target already has an
        entry with the same name.
        """
        gallery = self.get_gallery(gallery_name)
        if gallery is None:
            return False
        coa = next((c for c in gallery["coats_of_arms"] if c["id"] == coa_id), None)
        if coa is None:
            return False

        target_gallery = target.get_gallery(gallery_name)
        if target_gallery is None:
            target_gallery = {"name": gallery_name, "description": "", "coats_of_arms": [],
                              "created": time.time(), "modified": time.time()}
            target.galleries.append(target_gallery)
        if not target._is_id_free(coa_id, target_gallery):
            return False

        src_image = self.get_image_file(coa_id)
        has_image = coa.get("has_image") and os.path.exists(src_image)
        if has_image:
            shutil.copy2(src_image, target.get_image_file(coa_id))

        moved = dict(coa)
        moved["has_image"] = bool(has_image)
        moved["modified"] = time.time()
        target_gallery["coats_of_arms"].append(moved)
        target_gallery["modified"] = time.time()
        target.save_galleries()

        gallery["coats_of_arms"].remove(coa)
        gallery["modified"] = time.time()
        self.save_galleries()
        if has_image:
            self._remove_image(coa_id)
        return True

    def parse_coa_name(self, coa_code: str) -> str:
        """
        Parse CoA name from code.

        Args:
            coa_code: CK3 CoA code

        Returns:
            Parsed name or "Unnamed CoA"
        """
        match = re.search(r'coa_rd_(\w+)_(\d+)', coa_code or "")
        if match:
            type_name = match.group(1)
            number = match.group(2)
            return f"{type_name.replace('_', ' ').title()} #{number}"
        return "Unnamed CoA"

    def get_all_tags(self, gallery_name: str) -> List[str]:
        """Get all unique tags from a gallery."""
        gallery = self.get_gallery(gallery_name)
        if gallery is None:
            return []
        tags = set()
        for coa in gallery["coats_of_arms"]:
            tags.update(coa.get("tags", []))
        return sorted(tags)

    # Export / import (folder format, same layout as character galleries)

    def export_gallery(self, name: str, export_dir: str) -> bool:
        """Export a gallery to <export_dir>/<name>/coats_of_arms.json plus images/."""
        gallery = self.get_gallery(name)
        if gallery is None:
            return False
        out_dir = os.path.join(export_dir, name)
        images_out = os.path.join(out_dir, "images")
        os.makedirs(images_out, exist_ok=True)

        for coa in gallery["coats_of_arms"]:
            src = self.get_image_file(coa["id"])
            if coa.get("has_image") and os.path.exists(src):
                shutil.copy2(src, os.path.join(images_out, os.path.basename(src)))

        atomic_write_json(os.path.join(out_dir, "coats_of_arms.json"), gallery)
        return True

    def import_gallery(self, import_dir: str, gallery_name: str) -> bool:
        """
        Import a gallery folder created by export_gallery().

        Refuses if the gallery name is taken. CoA names that already exist in
        this database get a numeric suffix so no image is overwritten.
        """
        json_file = os.path.join(import_dir, "coats_of_arms.json")
        images_folder = os.path.join(import_dir, "images")
        if not gallery_name or self.get_gallery(gallery_name) is not None:
            return False
        if not os.path.exists(json_file):
            return False

        try:
            with open(json_file, 'r', encoding='utf-8-sig') as f:
                data = json.load(f)
        except (ValueError, OSError):
            return False
        if isinstance(data, list):  # accept a plain list of CoAs
            data = {"coats_of_arms": data}
        if not isinstance(data, dict):
            return False

        new_gallery = {
            "name": gallery_name,
            "description": data.get("description", ""),
            "coats_of_arms": [],
            "created": time.time(),
            "modified": time.time()
        }

        for coa in data.get("coats_of_arms", []):
            if not isinstance(coa, dict) or not str(coa.get("id", "")).strip():
                continue
            new_id = str(coa["id"]).strip()
            base, counter = new_id, 2
            while not self._is_id_free(new_id, new_gallery) or new_id in self._all_ids() or \
                    os.path.exists(self.get_image_file(new_id)):
                new_id = f"{base} ({counter})"
                counter += 1

            entry = dict(coa)
            entry["id"] = new_id
            entry["has_image"] = False
            src = os.path.join(images_folder, os.path.basename(self.get_image_file(coa["id"])))
            if os.path.exists(src):
                entry["has_image"] = self._save_image(src, new_id)
            new_gallery["coats_of_arms"].append(entry)

        self.galleries.append(new_gallery)
        self.save_galleries()
        return True
