"""
Gallery Manager Module
Handles character galleries, data persistence, and character management.
"""

import json
import os
import shutil
import uuid
import time
import re
import logging
from typing import List, Dict, Optional, Any

from utils.file_utils import atomic_write_json

from paths import DEFAULT_DB_DIR

logger = logging.getLogger(__name__)


class GalleryManager:
    """Manages character galleries and their persistence."""

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Sanitize a character name to be used as a filename."""
        # Replace problematic characters with underscores
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', name)
        # Replace spaces with underscores
        sanitized = sanitized.replace(' ', '_')
        # Remove leading/trailing spaces and dots
        sanitized = sanitized.strip('. ')
        # Limit length to 100 characters
        sanitized = sanitized[:100]
        # If empty after sanitization, use 'character'
        return sanitized if sanitized else 'character'

    def __init__(self, data_dir: str = "character_data", base_dir: str = None, db_name: str = "Default"):
        """
        Initialize the gallery manager.

        Args:
            data_dir: Directory to store gallery data and images (relative to database folder)
            base_dir: Base directory for all databases
            db_name: Database name
        """
        self.base_dir = base_dir or str(DEFAULT_DB_DIR)
        self.db_name = db_name
        self.db_folder = os.path.join(base_dir, f"Database_{db_name}")
        self.data_dir = os.path.join(self.db_folder, data_dir)
        self.data_file = os.path.join(self.data_dir, "characters.json")
        self.images_dir = os.path.join(self.data_dir, "images")

        # Create directories if they don't exist
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.images_dir, exist_ok=True)

        # Load or initialize galleries
        self.galleries = self._load_galleries()

    @staticmethod
    def _default_galleries() -> List[Dict[str, Any]]:
        return [{"name": "Default", "characters": []}]

    def _load_galleries(self) -> List[Dict[str, Any]]:
        """
        Load galleries from JSON file or create default.

        If the file exists but cannot be read, it is renamed (kept as a
        backup) so that the next save does not overwrite the original data.
        """
        if not os.path.exists(self.data_file):
            return self._default_galleries()

        try:
            with open(self.data_file, 'r', encoding='utf-8-sig') as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("characters.json must contain a list of galleries")
            for gallery in data:
                gallery.setdefault("characters", [])
            return data
        except (ValueError, OSError) as e:
            stamp = time.strftime("%Y%m%d_%H%M%S")
            backup = os.path.join(self.data_dir, f"characters.corrupt-{stamp}.json")
            try:
                os.replace(self.data_file, backup)
                logger.error(f"Corrupt gallery file moved to {backup}: {e}")
            except OSError:
                logger.error(f"Corrupt gallery file could not be moved: {e}")
            return self._default_galleries()

    def save_galleries(self) -> None:
        """Save galleries to JSON file."""
        try:
            logger.info(f"Saving galleries to {self.data_file}")
            atomic_write_json(self.data_file, self.galleries)
            logger.info(f"Successfully saved {len(self.galleries)} galleries")
        except Exception as e:
            logger.error(f"Error saving galleries to {self.data_file}: {str(e)}", exc_info=True)
            raise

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

    def load_gallery(self, name: str) -> Optional[Dict[str, Any]]:
        """Load a gallery by name (same as get_gallery)."""
        return self.get_gallery(name)

    def get_characters(self, name: str) -> List[Dict[str, Any]]:
        """Return the characters of a gallery (empty list if it does not exist)."""
        gallery = self.get_gallery(name)
        return gallery["characters"] if gallery else []

    # Image helpers

    def _unique_image_path(self, base_name: str, exclude: Optional[str] = None, ext: str = ".webp") -> str:
        """Return a free image path in images_dir based on base_name."""
        dest = os.path.join(self.images_dir, f"{base_name}{ext}")
        counter = 1
        while os.path.exists(dest) and dest != exclude:
            dest = os.path.join(self.images_dir, f"{base_name}_{counter}{ext}")
            counter += 1
        return dest

    def _store_image(self, name: str, src_path: str) -> Optional[str]:
        """Copy an image into images_dir, named after the character. Returns the new path."""
        ext = os.path.splitext(src_path)[1].lower() or ".png"
        dest = self._unique_image_path(self._sanitize_filename(name), ext=ext)
        try:
            if os.path.abspath(dest) != os.path.abspath(src_path):
                shutil.copy2(src_path, dest)
            return dest
        except OSError as e:
            logger.warning(f"Failed to copy image for '{name}': {str(e)}")
            return None

    def create_gallery(self, name: str) -> bool:
        """
        Create a new gallery.

        Args:
            name: Name for the new gallery

        Returns:
            True if created successfully, False if name already exists
        """
        try:
            logger.info(f"Creating gallery: {name}")
            if any(g["name"] == name for g in self.galleries):
                logger.warning(f"Gallery '{name}' already exists")
                return False

            self.galleries.append({
                "name": name,
                "characters": [],
                "created": time.time(),
                "modified": time.time()
            })
            self.save_galleries()
            logger.info(f"Successfully created gallery: {name}")
            return True
        except Exception as e:
            logger.error(f"Error creating gallery '{name}': {str(e)}", exc_info=True)
            return False

    def rename_gallery(self, old_name: str, new_name: str) -> bool:
        """Rename a gallery."""
        if not new_name or any(g["name"] == new_name for g in self.galleries):
            return False

        gallery = self.get_gallery(old_name)
        if gallery:
            gallery["name"] = new_name
            gallery["modified"] = time.time()
            self.save_galleries()
            return True
        return False

    def delete_gallery(self, name: str) -> bool:
        """Delete a gallery and all its character images."""
        if len(self.galleries) <= 1:
            return False  # Don't delete the last gallery

        gallery = self.get_gallery(name)
        if not gallery:
            return False

        # Remove all character images
        for char in gallery["characters"]:
            img_path = char.get("image")
            if img_path and os.path.exists(img_path):
                try:
                    os.remove(img_path)
                except OSError:
                    pass

        self.galleries.remove(gallery)
        self.save_galleries()
        return True

    def add_character(self, gallery_name: str, name: str, dna: str = "",
                     tags: List[str] = None, image_path: Optional[str] = None,
                     dna_persistent: str = "") -> Optional[str]:
        """
        Add a new character to a gallery.

        Args:
            gallery_name: Name of the gallery
            name: Character name
            dna: Character DNA string
            tags: List of tags
            image_path: Path to character portrait image

        Returns:
            Character ID if successful, None otherwise
        """
        try:
            logger.info(f"Adding character '{name}' to gallery '{gallery_name}'")
            gallery = self.get_gallery(gallery_name)
            if not gallery:
                logger.warning(f"Gallery '{gallery_name}' not found")
                return None

            char_id = str(uuid.uuid4())
            character = {
                'id': char_id,
                'name': name,
                'dna': dna,
                'dna_persistent': dna_persistent,
                'tags': tags or [],
                'image': None,
                'created': time.time(),
                'modified': time.time()
            }

            if image_path and os.path.exists(image_path):
                character['image'] = self._store_image(name, image_path)

            gallery["characters"].append(character)
            gallery["modified"] = time.time()
            self.save_galleries()
            logger.info(f"Successfully added character '{name}' with ID {char_id}")
            return char_id
        except Exception as e:
            logger.error(f"Error adding character '{name}' to gallery '{gallery_name}': {str(e)}", exc_info=True)
            return None

    def update_character(self, gallery_name: str, char_id: str,
                        name: Optional[str] = None, dna: Optional[str] = None,
                        tags: Optional[List[str]] = None,
                        dna_persistent: Optional[str] = None) -> bool:
        """Update a character's information."""
        gallery = self.get_gallery(gallery_name)
        if not gallery:
            return False

        for char in gallery["characters"]:
            if char["id"] == char_id:
                # If name is changing and character has an image, rename the image file
                old_image = char.get("image")
                if name is not None and name != char.get("name") and old_image and os.path.exists(old_image):
                    new_image = self._unique_image_path(self._sanitize_filename(name), exclude=old_image)
                    if new_image != old_image:
                        try:
                            os.rename(old_image, new_image)
                            char["image"] = new_image
                        except OSError:
                            pass  # Keep old image path if rename fails

                if name is not None:
                    char["name"] = name
                if dna is not None:
                    char["dna"] = dna
                if dna_persistent is not None:
                    char["dna_persistent"] = dna_persistent
                if tags is not None:
                    char["tags"] = tags
                char["modified"] = time.time()
                gallery["modified"] = time.time()
                self.save_galleries()
                return True
        return False

    def set_favorite(self, gallery_name: str, char_id: str, value: bool) -> bool:
        """Mark or unmark a character as favorite."""
        gallery = self.get_gallery(gallery_name)
        if not gallery:
            return False
        for char in gallery["characters"]:
            if char["id"] == char_id:
                char["favorite"] = bool(value)
                char["modified"] = time.time()
                self.save_galleries()
                return True
        return False

    def delete_character(self, gallery_name: str, char_id: str) -> bool:
        """Delete a character and its image."""
        try:
            logger.info(f"Deleting character {char_id} from gallery '{gallery_name}'")
            gallery = self.get_gallery(gallery_name)
            if not gallery:
                logger.warning(f"Gallery '{gallery_name}' not found")
                return False

            for i, char in enumerate(gallery["characters"]):
                if char["id"] == char_id:
                    char_name = char.get('name', 'Unknown')
                    img_path = char.get("image")
                    if img_path and os.path.exists(img_path):
                        try:
                            os.remove(img_path)
                            logger.info(f"Deleted image: {img_path}")
                        except OSError as e:
                            logger.warning(f"Failed to delete image {img_path}: {str(e)}")

                    gallery["characters"].pop(i)
                    gallery["modified"] = time.time()
                    self.save_galleries()
                    logger.info(f"Successfully deleted character '{char_name}' ({char_id})")
                    return True

            logger.warning(f"Character {char_id} not found in gallery '{gallery_name}'")
            return False
        except Exception as e:
            logger.error(f"Error deleting character {char_id} from '{gallery_name}': {str(e)}", exc_info=True)
            return False

    def set_character_image(self, gallery_name: str, char_id: str, image_path: str) -> bool:
        """Set or update a character's portrait image."""
        gallery = self.get_gallery(gallery_name)
        if not gallery:
            return False

        for char in gallery["characters"]:
            if char["id"] == char_id:
                old_image = char.get("image")
                dest = self._unique_image_path(self._sanitize_filename(char.get("name", "")) or char_id,
                                               exclude=old_image)
                try:
                    # Copy the new image first; only then remove the old one
                    shutil.copy2(image_path, dest)
                except OSError:
                    return False

                if old_image and old_image != dest and os.path.exists(old_image):
                    try:
                        os.remove(old_image)
                    except OSError:
                        pass

                char["image"] = dest
                char["modified"] = time.time()
                gallery["modified"] = time.time()
                self.save_galleries()
                return True
        return False

    def move_character_to(self, char_id: str, gallery_name: str, target: "GalleryManager") -> bool:
        """
        Move a character (data and portrait) to a gallery of another database.

        The target gallery is created if it does not exist there.

        Returns:
            True if the character was moved
        """
        gallery = self.get_gallery(gallery_name)
        if not gallery:
            return False

        char = next((c for c in gallery["characters"] if c["id"] == char_id), None)
        if char is None:
            return False

        # Copy the portrait into the target database first
        old_image = char.get("image")
        new_image = None
        if old_image and os.path.exists(old_image):
            new_image = target._store_image(char.get("name", ""), old_image)

        target_gallery = target.get_gallery(gallery_name)
        if target_gallery is None:
            target_gallery = {"name": gallery_name, "characters": [],
                              "created": time.time(), "modified": time.time()}
            target.galleries.append(target_gallery)

        moved = dict(char)
        moved["image"] = new_image
        moved["modified"] = time.time()
        target_gallery["characters"].append(moved)
        target_gallery["modified"] = time.time()
        target.save_galleries()

        # Remove the character from this database only after the target is saved
        gallery["characters"].remove(char)
        gallery["modified"] = time.time()
        self.save_galleries()
        if old_image and new_image and os.path.exists(old_image) and os.path.abspath(old_image) != os.path.abspath(new_image):
            try:
                os.remove(old_image)
            except OSError:
                pass
        return True

    def export_gallery(self, gallery_name: str, export_dir: str) -> bool:
        """
        Export a gallery to a folder: characters.json plus images/<id>.png.

        Local image paths are not written to the export file.
        """
        gallery = self.get_gallery(gallery_name)
        if not gallery:
            return False

        out_dir = os.path.join(export_dir, gallery_name)
        images_out = os.path.join(out_dir, "images")
        os.makedirs(images_out, exist_ok=True)

        exported = []
        for char in gallery["characters"]:
            item = dict(char)
            img_path = char.get("image")
            item["image"] = None
            if img_path and os.path.exists(img_path):
                ext = os.path.splitext(img_path)[1].lower() or ".png"
                shutil.copy2(img_path, os.path.join(images_out, f"{char['id']}{ext}"))
            exported.append(item)

        atomic_write_json(os.path.join(out_dir, "characters.json"), exported)
        return True

    def import_gallery(self, import_dir: str, gallery_name: str) -> bool:
        """
        Import a gallery folder as a new gallery.

        Refuses to import if a gallery with the same name already exists.
        Every character receives a new ID, so importing the same file twice
        never creates duplicate IDs.
        """
        json_file = os.path.join(import_dir, "characters.json")
        images_folder = os.path.join(import_dir, "images")

        if not gallery_name or self.get_gallery(gallery_name) is not None:
            logger.warning(f"Cannot import gallery '{gallery_name}': name is empty or already exists")
            return False
        if not os.path.exists(json_file):
            return False

        try:
            with open(json_file, 'r', encoding='utf-8-sig') as f:
                chars = json.load(f)
        except (ValueError, OSError):
            return False
        if not isinstance(chars, list):
            return False

        new_gallery = {
            "name": gallery_name,
            "characters": [],
            "created": time.time(),
            "modified": time.time()
        }

        for char in chars:
            if not isinstance(char, dict):
                continue
            old_id = str(char.get("id", ""))
            # Portrait: exported as <id>.png; older exports use the original file name
            candidates = [f"{old_id}{e}" for e in (".webp", ".png", ".gif", ".webm")]
            if char.get("image"):
                candidates.append(os.path.basename(str(char["image"])))
            src_img = next((os.path.join(images_folder, c) for c in candidates
                            if os.path.exists(os.path.join(images_folder, c))), None)

            new_char = dict(char)
            new_char["id"] = str(uuid.uuid4())
            new_char["image"] = self._store_image(new_char.get("name", ""), src_img) if src_img else None
            new_gallery["characters"].append(new_char)

        self.galleries.append(new_gallery)
        self.save_galleries()
        return True
