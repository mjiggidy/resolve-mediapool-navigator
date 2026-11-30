import enum

class MPNBookmarksCallbacks(enum.Enum):
	"""Available callbacks from the Bookmarks controller"""

	FOLDER_HIGHLIGHTED = enum.auto()
	"""User highlighted a folder path"""

	FOLDER_CHOSEN      = enum.auto()
	"""User activated a folder path"""

	FOLDER_ADDED       = enum.auto()
	"""User added a new folder"""

	FOLDER_REMOVED     = enum.auto()
	"""A folder was removed"""

	FILTER_UPDATED     = enum.auto()
	"""The filter was updated (returns how many are hidden)"""