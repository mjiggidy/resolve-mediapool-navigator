from __future__ import annotations

import typing, logging

from mediapoolinput import MPILineEditCallbacks, MPILineEditController
from resolvecommon import folders

from . import _mainwidget

from .. import __VERSION__,PREVENT_INVALID_BOOKMARKS

from ..bookmarks import MPNBookmarksController, MPNBookmarksCallbacks
from ..suggestionsbox import MPNSuggestionsBoxController
from ..buttonchanger import MPNButtonChanger, MPNButtonStates

if typing.TYPE_CHECKING:
	import DaVinciResolveScript as dvrtypes

KEY_ARROW_UP   = 16777235
KEY_ARROW_DOWN = 16777237
KEY_DELETE     = 16777223
KEY_BACKSPACE  = 16777219
KEY_ALT        = 16777251  # TODO: Verify on Wandows

_logger = logging.getLogger(__name__)

class MPNMainWidgetController:
	"""Main widget controller"""

	def __init__(self, project_manager:dvrtypes.ProjectManager, main_widget:_mainwidget.MPNMainWindow):

		self._resolve_project_manager = project_manager
		self._main_widget = main_widget

		#self.set_info_label(version_string=__VERSION__, github_url=URL_GITHUB, donate_url=URL_DONATE)

		self._media_pool_input_controller = MPILineEditController(self._resolve_project_manager, self._main_widget.media_pool_path_editor())
		self._bookmarks_controller        = MPNBookmarksController(self._main_widget.bookmark_list_view())
		self._suggestions_controller      = MPNSuggestionsBoxController(self._main_widget.media_pool_path_combo())
		self._button_changer              = MPNButtonChanger()

		self._media_pool_input_controller.current_folder_info().register_callback(MPILineEditCallbacks.CURRENT_FOLDER_CHANGED, self._on_current_folder_changed)
		self._media_pool_input_controller.current_folder_info().register_callback(MPILineEditCallbacks.PATH_VALIDITY_CHANGED, self._on_path_validity_changed)
		
		self._bookmarks_controller.register_callback(MPNBookmarksCallbacks.FOLDER_HIGHLIGHTED, self._on_bookmark_highlighted)
		self._bookmarks_controller.register_callback(MPNBookmarksCallbacks.FOLDER_CHOSEN,      self._on_path_submitted)
		self._bookmarks_controller.register_callback(MPNBookmarksCallbacks.FOLDER_ADDED,       self._on_bookmark_added)
		self._bookmarks_controller.register_callback(MPNBookmarksCallbacks.FOLDER_REMOVED,     self._on_bookmark_removed)
		self._bookmarks_controller.register_callback(MPNBookmarksCallbacks.FILTER_UPDATED,     self._on_bookmarks_filtered)

		self._button_changer.register_button(self._main_widget.bookmarks_sort_button(),      MPNButtonStates.ALT, "𝐙-𝐀")
		self._button_changer.register_button(self._main_widget.button_add_bookmark(),        MPNButtonStates.ALT, "⇅")
#		self._button_changer.register_button(self._main_widget.bookmarks_move_up_button(),   MPNButtonStates.ALT, "⥣")
#		self._button_changer.register_button(self._main_widget.bookmarks_move_down_button(), MPNButtonStates.ALT, "⥥")

	def register_window_handle(self, window_handle:object):
		"""Regsiter event handlers from the window"""
		
		window_handle.On[self._main_widget.button_use_current().ID].Clicked           = self._on_set_current_button_clicked
		window_handle.On[self._main_widget.media_pool_path_editor().ID].ReturnPressed = self._on_path_submitted

		window_handle.On[self._main_widget.bookmarks_move_up_button().ID].Clicked     = lambda ev: self._bookmarks_controller.reorder_selection()
		window_handle.On[self._main_widget.bookmarks_move_down_button().ID].Clicked   = lambda ev: self._bookmarks_controller.reorder_selection(move_up=False)
		window_handle.On[self._main_widget.bookmarks_delete_button().ID].Clicked      = lambda ev: self._bookmarks_controller.remove_selected_folder_path()
		window_handle.On[self._main_widget.bookmarks_sort_button().ID].Clicked        = lambda ev: self._bookmarks_controller.sort_reverse() if ev["modifiers"]["AltModifier"] else self._bookmarks_controller.sort_alphabetically()
		window_handle.On[self._main_widget.bookmarks_filter_button().ID].Clicked      = self._on_bookmark_filter_button_toggled
		window_handle.On[self._main_widget.bookmarks_filter_text().ID].TextChanged    = lambda ev: self._bookmarks_controller.set_filter(ev["Text"])

		window_handle.On[self._main_widget.button_add_bookmark().ID].Clicked          = self._on_bookmark_button_clicked
		window_handle.On[window_handle.ID].KeyRelease                                 = self._on_key_released
		window_handle.On[window_handle.ID].KeyPress                                   = self._on_key_pressed

		self._media_pool_input_controller.register_window_handle(window_handle)
		self._bookmarks_controller.register_window_handle(window_handle)

# Event handlers

	def _on_key_released(self, event:dict):
		"""Handle key release events"""

		if event["IsAutoRepeat"]:
			return

		# ALT KEY RELEASED: Restore default button labels

		if event["Key"] == KEY_ALT:
			self._button_changer.set_state(MPNButtonStates.NORMAL)
			return

		if self._main_widget.bookmark_list_view().HasFocus():
			
			# DELETE/BACKSPACE RELEASED: Delete bookmark
			
			if event["Key"] in (KEY_DELETE, KEY_BACKSPACE):

				try:
					self._bookmarks_controller.remove_selected_folder_path()
				
				except ValueError as e:
					
					_logger.error("Error removing selected folder path from bookmarks: %s", e)
					_logger.debug("Additional info:", exc_info=True)

#			elif event["Key"] == KEY_ARROW_UP and event["Modifiers"]["ShiftModifier"]: # Alt+Up
#				self._bookmarks_controller.reorder_selection()

#			elif event["Key"] == KEY_ARROW_DOWN and event["Modifiers"]["ShiftModifier"]: # Alt+Down
#				self._bookmarks_controller.reorder_selection(move_up=False)

	def _on_key_pressed(self, event:dict):
		"""Handle key press events"""

		if event["IsAutoRepeat"]:
			return

		# ALT KEY PRESSED: Change button labels to alt labels

		if event["Key"] == KEY_ALT:
			self._button_changer.set_state(MPNButtonStates.ALT)
			return

# MPI Callbacks

	def _on_current_folder_changed(self, folder:dvrtypes.Folder):

		current_subfolder_paths = self._suggestions_controller.suggestions()
		new_subfolder_paths     = self._media_pool_input_controller.current_folder_info().sub_folder_paths()

		if set(current_subfolder_paths) == set(new_subfolder_paths):
			
			_logger.debug("Got `CURRENT_FOLDER_CHANGED`, but subfolders remain the same...")
			return

		_logger.debug("Setting new paths: %s (Currently: %s)", new_subfolder_paths, current_subfolder_paths)

		user_text = self._main_widget.media_pool_path_editor().Text
		
		self._suggestions_controller.set_suggestions(new_subfolder_paths)
		self._main_widget.media_pool_path_editor().Text = user_text

	def _on_path_validity_changed(self, is_valid:bool):

		if PREVENT_INVALID_BOOKMARKS:
			self._main_widget.button_add_bookmark().Enabled = is_valid

	def _on_path_submitted(self, event:dict):

		folder_path = self._main_widget.media_pool_path_editor().Text

		try:
			
			mp = self._resolve_project_manager.GetCurrentProject().GetMediaPool()

			if folder_path.strip():
				folder = folders.get_folder_from_path(folder_path, mp.GetRootFolder())
			
			else:
				folder = mp.GetRootFolder()
				
			mp.SetCurrentFolder(folder)

		except Exception as e:
			_logger.error("Error setting current folder to %s: %s", folder_path, e)
			_logger.debug("Additional info:", exc_info=True)

		self._bookmarks_controller.select_folder_path(folder_path)
		self._main_widget.media_pool_path_combo().SetFocus()

	def _on_set_current_button_clicked(self, event:dict):
		
		current_folder = self._resolve_project_manager.GetCurrentProject().GetMediaPool().GetCurrentFolder()

		if current_folder:
			self._media_pool_input_controller.set_path_from_folder(current_folder)

		self._main_widget._txt_media_pool_path.SetFocus("OtherFocusReason")

# Bookmark Callbacks

	def _on_bookmark_added(self, folder:str):

		if self._main_widget.bookmarks_layout().Hidden:
			self.toggle_bookmarks_list_visibility()

		self._update_bookmark_button_states()

	def _on_bookmark_removed(self, folder:str):

		self._update_bookmark_button_states()

	def _on_bookmark_button_clicked(self, event:dict):

		if(event["modifiers"]["AltModifier"]):
			self.toggle_bookmarks_list_visibility()

		else:
			
			self._bookmarks_controller.add_folder_path(self._main_widget.media_pool_path_editor().Text)

	def _on_bookmark_highlighted(self, folder_path:str):

		self._media_pool_input_controller.set_path_from_text(folder_path)

# Bookmark Filter Callbacks

	def _on_bookmarks_filtered(self, hidden_count:int):

		if not hidden_count:
			self._main_widget.bookmarks_filter_stats().Text = "Showing All"

		else:

			total = len(self._bookmarks_controller.folder_paths())
			self._main_widget.bookmarks_filter_stats().Text = f"{total-hidden_count} of {total}"

		self._update_bookmark_button_states()


	def _on_bookmark_filter_button_toggled(self, event:dict):

		window_handle = self._main_widget.filter_bookmarks_layout().Window()

		filters_will_be_visible = self._main_widget.filter_bookmarks_layout().Hidden

		self._main_widget.bookmarks_filter_button().Checked = filters_will_be_visible
		self._main_widget.filter_bookmarks_layout().Hidden  = not filters_will_be_visible

		if filters_will_be_visible:
			self._bookmarks_controller.set_filter(self._main_widget.bookmarks_filter_text().Text)

		else:
			self._bookmarks_controller.set_filter("")

		window_handle.RecalcLayout()

# UI Utilities

	def _update_bookmark_button_states(self, is_enabled:bool|None=None):

		is_enabled = self._bookmarks_controller.folder_paths() and not self._bookmarks_controller.filter_is_active() \
			if is_enabled is None else is_enabled

		for btn in self._main_widget.bookmark_buttons():
			btn.Enabled = is_enabled

	def toggle_bookmarks_list_visibility(self):
		"""Show/hide the bookmarks list"""

		window_handle  = self._main_widget.bookmarks_layout().Window()
		window_size    = list(window_handle.Size().values())
		bookmarks_size = list(self._main_widget.bookmarks_layout().Size().values())

		separator_padding = 5  # Trial and error.  Probably layout padding??

		if self._main_widget.bookmarks_layout().Hidden:

			# Show bookmarks layout

			new_height = window_size[1] + bookmarks_size[1] + separator_padding
			
			self._main_widget.bookmarks_layout().Hidden = False
			
			window_handle.Resize({1: window_size[0], 2: new_height})
			window_handle.RecalcLayout()

		else:

			# Hid bookmarks layout
			
			new_height = window_size[1] - bookmarks_size[1] - separator_padding
			
			self._main_widget.bookmarks_layout().Hidden = True
			
			window_handle.RecalcLayout()
			window_handle.Resize({1: window_size[0], 2: new_height})

	def bookmarks_list_visible(self) -> bool:
		"""Current bookmarks list visibility"""

		return not self._main_widget.bookmarks_layout().Hidden

# Getters Setters

	def set_current_path_from_folder(self, folder:dvrtypes.Folder):
		"""Set the current path from a Media Pool Folder handle"""

		self._media_pool_input_controller.set_path_from_folder(folder)

	def set_info_label(self, /, version_string:str, github_url:str, donate_url:str=""):
		"""Set details on the info label footer"""
		
		parts = [
			f"<a href=\"{github_url}/releases/latest\">v{version_string}</a>",
			f"<a href=\"{github_url}/wiki/\">Wiki</a>",
		]

		if donate_url:
			parts.append(f"<a href=\"{donate_url}\">Donate</a>")

		self._main_widget.info_label().Text = " | ".join(parts)

	def bookmarks_controller(self) -> MPNBookmarksController:
		"""Bookmarks list controller"""

		return self._bookmarks_controller

	def suggestions_box_controller(self) -> MPNSuggestionsBoxController:
		"""Combo box suggestions controller"""

		return self._suggestions_controller

	def main_widget(self) -> _mainwidget.MPNMainWindow:
		"""The main widget this controller is assigned to"""

		return self._main_widget