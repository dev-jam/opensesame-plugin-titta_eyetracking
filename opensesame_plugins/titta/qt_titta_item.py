"""
This file is part of opensesame-plugin-titta_eyetracking.

Copyright (C) 2023-2026 Bob Rosbag <mail@bobrosbag.nl>, Diederick C. Niehorster, Marcus Nyström

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

SPDX-License-Identifier: GPL-3.0-or-later
"""

__author__ = "Bob Rosbag"
__license__ = "GPL-3.0-or-later"

from libopensesame.oslogging import oslogger
from libqtopensesame.items.qtautoplugin import QtAutoPlugin
from qtpy import QtCore, QtWidgets


class QtTittaItem(QtAutoPlugin):
    """GUI base class of the Titta items. Enables controls only while their
    checkbox is checked; subclasses list them in `dependent_controls`.
    Subclasses with many controls set `scroll_controls` and can arrange
    them in `control_groups`.
    """

    # {checkbox name: [names of the controls it enables]}
    dependent_controls = {}
    # Put the controls in a scroll area. OpenSesame has none: when the item
    # pane is lower than the controls need, it squeezes every row and the
    # texts are cut off.
    scroll_controls = False
    # Group boxes in columns: [[(group title, [control names]), ...], ...],
    # one list per column. Controls that are in no group stay above them.
    control_groups = []

    def __init__(self, plugin_file):
        super().__init__(plugin_file)
        self._need_to_connect = True

    def init_edit_widget(self):
        super().init_edit_widget()
        if self.control_groups:
            self._group_controls()
        if self.scroll_controls:
            self._put_controls_in_scroll_area()

    def _group_controls(self):
        # QtPlugin.add_control() puts each control as a row in edit_grid, a
        # QFormLayout (OpenSesame 4.0.37 and 4.1.25)
        form = getattr(self, 'edit_grid', None)
        if not isinstance(form, QtWidgets.QFormLayout):
            oslogger.warning(
                f'{self.name}: unknown layout of the item controls, they are '
                f'not grouped')
            return
        columns = QtWidgets.QHBoxLayout()
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(2 * form.horizontalSpacing())
        for column in self.control_groups:
            column_widget = QtWidgets.QWidget()
            # The line edits expand horizontally; the column doesn't
            column_widget.setSizePolicy(
                QtWidgets.QSizePolicy.Maximum, QtWidgets.QSizePolicy.Preferred)
            column_layout = QtWidgets.QVBoxLayout(column_widget)
            column_layout.setContentsMargins(0, 0, 0, 0)
            column_layout.setSpacing(form.verticalSpacing())
            labels = []
            for title, names in column:
                group = QtWidgets.QGroupBox(title)
                group_form = QtWidgets.QFormLayout(group)
                group_form.setLabelAlignment(form.labelAlignment())
                group_form.setFieldGrowthPolicy(form.fieldGrowthPolicy())
                group_form.setHorizontalSpacing(form.horizontalSpacing())
                group_form.setVerticalSpacing(form.verticalSpacing())
                for name in names:
                    label, field = self._take_row(form, getattr(self, name))
                    group_form.addRow(label, field)
                    labels.append(label)
                column_layout.addWidget(group)
            column_layout.addStretch()
            # Align the fields of all groups in a column
            width = max(label.sizeHint().width() for label in labels)
            for label in labels:
                label.setMinimumWidth(width)
            columns.addWidget(column_widget, 0, QtCore.Qt.AlignTop)
        columns.addStretch()
        columns_widget = QtWidgets.QWidget()
        columns_widget.setLayout(columns)
        form.addRow(columns_widget)

    @staticmethod
    def _take_row(form, widget):
        # A control with `info` is inside a container widget
        row, _ = form.getWidgetPosition(widget)
        while row < 0:
            widget = widget.parentWidget()
            row, _ = form.getWidgetPosition(widget)
        taken = form.takeRow(row)
        return taken.labelItem.widget(), taken.fieldItem.widget()

    def _put_controls_in_scroll_area(self):
        # edit_vbox holds the form with the controls, the texts and a
        # stretch (QtItem.init_edit_widget() and QtPlugin.add_text(), same
        # in OpenSesame 4.0.37 and 4.1.25)
        vbox = getattr(self, 'edit_vbox', None)
        if not isinstance(vbox, QtWidgets.QVBoxLayout):
            oslogger.warning(
                f'{self.name}: unknown layout of the item controls, they are '
                f'not put in a scroll area')
            return
        content = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(vbox.spacing())
        while vbox.count():
            entry = vbox.takeAt(0)
            if entry.widget() is not None:
                layout.addWidget(entry.widget())
            elif entry.layout() is not None:
                layout.addLayout(entry.layout())
            else:
                layout.addStretch()
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll_area.setWidget(content)
        vbox.addWidget(scroll_area)

    def auto_edit_widget(self):
        super().auto_edit_widget()
        if not self._need_to_connect:
            return
        self._need_to_connect = False
        for checkbox, controls in self.dependent_controls.items():
            for control in controls:
                getattr(self, checkbox).toggled.connect(
                    getattr(self, control).setEnabled)

    def edit_widget(self):
        widget = super().edit_widget()
        # auto_edit_widget() enables the checkboxes and comboboxes again on
        # each refresh, so set the state here
        for checkbox, controls in self.dependent_controls.items():
            for control in controls:
                getattr(self, control).setEnabled(
                    getattr(self, checkbox).isChecked())
        return widget
