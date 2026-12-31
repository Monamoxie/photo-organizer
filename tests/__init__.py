import os
import tempfile

# Tests use the default settings and a throwaway data folder, whatever this machine has set up.
os.environ["PHOTO_ORGANIZER_CONFIG"] = os.path.join(tempfile.gettempdir(), "photo-organizer-no-config.json")
os.environ["PHOTO_ORGANIZER_DATA"] = tempfile.mkdtemp(prefix="photo-organizer-test-")
os.environ["PHOTO_ORGANIZER_REEXEC"] = "1"  # never hand over to another Python while testing
