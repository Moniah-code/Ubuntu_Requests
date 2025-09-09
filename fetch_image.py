
"""
fetch_image.py
----------------
A small, robust script to fetch an image from a URL and save it to a local folder.

Ubuntu Principles
- Community: Connects to the wider web by downloading shared images.
- Respect: Handles errors gracefully and informs the user without crashing.
- Sharing: Organizes fetched images in a "Fetched_Images" directory for easy sharing.
- Practicality: A simple, reusable tool for everyday use.

Requirements
- requests (install with: pip install requests)
"""

import os
import re
import uuid
import time
import mimetypes
from urllib.parse import urlparse, unquote
import requests


FOLDER_NAME = "Fetched_Images"


def ensure_folder(path: str = FOLDER_NAME) -> str:
    os.makedirs(path, exist_ok=True)  # Respect & Sharing
    return path


def sanitize_filename(name: str, default: str = "image") -> str:
    # keep letters, numbers, dashes, underscores, and dots; collapse spaces to underscores
    name = name.strip().replace(" ", "_")
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return safe or default


def filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    # Decode path and extract the basename
    basename = os.path.basename(unquote(parsed.path))
    # Remove any trailing dots or empty names
    return basename if basename and basename not in {".", ".."} else ""


def normalize_image_ext(ext: str) -> str:
    if not ext:
        return ""
    ext = ext.lower()
    # Normalize common image extensions
    mapping = {
        ".jpeg": ".jpg",
        ".jpe": ".jpg",
        ".tiff": ".tif",
    }
    return mapping.get(ext, ext)


def ext_from_content_type(content_type: str) -> str:
    """
    Try to guess a file extension from Content-Type header.
    """
    if not content_type:
        return ""
    ctype = content_type.split(";")[0].strip().lower()
    # First try Python's mapping
    guessed = mimetypes.guess_extension(ctype) or ""
    guessed = normalize_image_ext(guessed)

    # Fallbacks for some common types
    fallback = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp",
        "image/bmp": ".bmp",
        "image/svg+xml": ".svg",
        "image/tiff": ".tif",
        "image/x-icon": ".ico",
    }.get(ctype, "")

    return guessed or fallback


def ensure_extension(filename: str, content_type: str) -> str:
    """
    Ensure the filename has a sensible image extension.
    """
    root, ext = os.path.splitext(filename)
    ext = normalize_image_ext(ext)
    if ext:
        return filename  # already has an extension

    guessed_ext = ext_from_content_type(content_type)
    if not guessed_ext:
        guessed_ext = ".bin"  # last resort if server doesn't send a type

    return f"{root or 'image'}{guessed_ext}"


def unique_name_in(folder: str, filename: str) -> str:
    """
    Avoid overwriting: if the file exists, add a short suffix.
    """
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(folder, filename)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(folder, f"{base}_{counter}{ext}")
        counter += 1
    return candidate


def generate_fallback_filename(ext: str = "") -> str:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    short_id = uuid.uuid4().hex[:6]
    return f"image_{stamp}_{short_id}{ext}"


def fetch_image(url: str, timeout: int = 15) -> str:
    """
    Download an image from the given URL and save it in Fetched_Images.
    Returns the saved file path, or raises an exception.
    """
    # Basic validation
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Please provide a valid HTTP/HTTPS URL.")

    folder = ensure_folder(FOLDER_NAME)

    # Be polite to servers: include a simple User-Agent
    headers = {
        "User-Agent": "ImageFetcher/1.0 (+https://example.com)"
    }

    try:
        with requests.get(url, stream=True, timeout=timeout, headers=headers) as resp:
            # Respect: tell the user clearly if there's an HTTP problem
            resp.raise_for_status()

            # Decide filename
           # 1) Try from the URL path
            name = filename_from_url(url)
            name = sanitize_filename(name)

            # 2) Ensure we have a good extension (use server's Content-Type if needed)
            content_type = resp.headers.get("Content-Type", "")
            if not name:
                # If URL doesn't contain a name, generate one from content-type
                ext = ext_from_content_type(content_type) or ".bin"
                name = generate_fallback_filename(ext)
            else:
                name = ensure_extension(name, content_type)

            # 3) Avoid overwriting existing files
            dest_path = unique_name_in(folder, name)

            # Save in binary mode, streaming in chunks
            with open(dest_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:  # filter out keep-alive chunks
                        f.write(chunk)

        return dest_path

    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else "unknown"
        raise RuntimeError(f"HTTP error {status}: could not fetch the image.") from e
    except requests.exceptions.ConnectionError as e:
        raise RuntimeError("Connection error: please check your internet connection or the URL.") from e
    except requests.exceptions.Timeout as e:
        raise RuntimeError("Request timed out: the server took too long to respond.") from e
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Network error: {e}") from e


def main():
    try:
        url_list= []
        print("enter the list of url images: (type false to stop loop)")
        while True:
            url = input("Enter an image URL: ").strip()
            if url == "False":
                print("Thank you for your images")
            elif not url:
                print("No URL provided. Exiting.")
                return
            else:
                url_list.append(url)
                for url in url_list:
                    saved_path = fetch_image(url)
                    print(f"Success! Image saved to: {saved_path}")
    except ValueError as ve:
        print(f"Invalid input: {ve}")
    except RuntimeError as re_err:
        print(f"Sorry, something went wrong: {re_err}")
    except Exception as ex:
        # Last-resort catch to avoid crashing; still show useful info.
        print(f"Unexpected error: {ex}")


if __name__ == "__main__":
    main()
