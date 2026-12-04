import os
import sys
import unittest
import tkinter as tk
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui_dashboard import AnalyticsView

class TestAnalyticsView(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.controller = MagicMock()
        self.view = AnalyticsView(self.root, self.controller)

    def tearDown(self):
        self.root.destroy()

    @patch('gui_dashboard.db_manager')
    @patch('gui_dashboard.analytics_engine')
    @patch('gui_dashboard.FigureCanvasTkAgg')
    def test_draw_all_rooms_view_layout(self, mock_canvas, mock_analytics, mock_db):
        """Verify `tight_layout` is called in the all-rooms view."""
        # Mock data
        mock_db.get_all_rooms.return_value = [{'room_id': 'Room1'}, {'room_id': 'Room2'}]
        mock_analytics.calculate_health_score.return_value = (80,)
        mock_db.get_all_logs.return_value = [{'date': '2023-01-01', 'subject': 'Math'}]

        # Access the underlying Figure object
        fig = self.view.draw_charts.__globals__['Figure'](figsize=(12, 8))

        # Spy on tight_layout
        fig.tight_layout = MagicMock()

        # Call the method
        with patch('gui_dashboard.Figure', return_value=fig):
            self.view.draw_all_rooms_view(fig)

        # Assert that tight_layout was called
        fig.tight_layout.assert_called_once()
        
        # Check tick params
        ax1 = fig.axes[0]
        # Get the first tick label and check its properties
        tick_label = ax1.get_xticklabels()[0]
        self.assertEqual(tick_label.get_rotation(), 45)
        self.assertEqual(tick_label.get_ha(), 'right')


    @patch('gui_dashboard.db_manager')
    @patch('gui_dashboard.analytics_engine')
    @patch('gui_dashboard.FigureCanvasTkAgg')
    def test_draw_single_room_view_layout(self, mock_canvas, mock_analytics, mock_db):
        """Verify `tight_layout` is called in the single-room view."""
        # Mock data
        mock_analytics.get_room_analytics.return_value = {
            'capacity': 50,
            'health_score': 90,
            'avg_occupancy': 30,
            'subject_counts': {'Math': 10, 'Science': 5},
            'trend': [('2023-01-01', 5)]
        }
        mock_db.get_equipment_context_for_room.return_value = [{'equipment_type': 'AC', 'total_quantity': 2}]
        
        # Access the underlying Figure object
        fig = self.view.draw_charts.__globals__['Figure'](figsize=(12, 9))

        # Spy on tight_layout
        fig.tight_layout = MagicMock()

        # Call the method
        with patch('gui_dashboard.Figure', return_value=fig):
            self.view.draw_single_room_view(fig, "Room1")

        # Assert that tight_layout was called
        fig.tight_layout.assert_called_once()
        
        # Check tick params on both axes that have them
        ax3 = fig.axes[2] # Equipment
        ax4 = fig.axes[3] # Trend
        
        tick_label_ax3 = ax3.get_xticklabels()[0]
        self.assertEqual(tick_label_ax3.get_rotation(), 45)
        self.assertEqual(tick_label_ax3.get_ha(), 'right')

        tick_label_ax4 = ax4.get_xticklabels()[0]
        self.assertEqual(tick_label_ax4.get_rotation(), 45)
        self.assertEqual(tick_label_ax4.get_ha(), 'right')


if __name__ == '__main__':
    unittest.main()
