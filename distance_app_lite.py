import sys
import webbrowser
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QListWidget, QListWidgetItem
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
import requests
from math import radians, cos, sin, asin, sqrt

class GeocoderThread(QThread):
    result_found = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, location_name):
        super().__init__()
        self.location_name = location_name
    
    def run(self):
        try:
            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": self.location_name, "format": "json", "limit": 10},
                headers={"User-Agent": "DistanceMeasureApp/1.0"}
            )
            response.raise_for_status()
            results = response.json()
            if results:
                self.result_found.emit(results)
            else:
                self.error_occurred.emit("검색 결과가 없습니다.")
        except Exception as e:
            self.error_occurred.emit(f"오류: {str(e)}")

class DistanceMeasureApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.start_location = None
        self.end_location = None
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("거리 측정 앱")
        self.setGeometry(100, 100, 700, 800)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        title = QLabel("거리 측정 앱")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)
        
        main_layout.addWidget(QLabel("출발지"))
        self.start_input = QLineEdit()
        self.start_input.setPlaceholderText("예: 서울역")
        self.start_input.returnPressed.connect(self.search_start_location)
        main_layout.addWidget(self.start_input)
        
        self.start_search_btn = QPushButton("출발지 조회")
        self.start_search_btn.clicked.connect(self.search_start_location)
        main_layout.addWidget(self.start_search_btn)
        
        self.start_results_list = QListWidget()
        self.start_results_list.itemClicked.connect(self.select_start_location)
        main_layout.addWidget(self.start_results_list)
        
        self.start_selected_label = QLabel("")
        main_layout.addWidget(self.start_selected_label)
        
        main_layout.addWidget(QLabel("도착지"))
        self.end_input = QLineEdit()
        self.end_input.setPlaceholderText("예: 부산역")
        self.end_input.returnPressed.connect(self.search_end_location)
        main_layout.addWidget(self.end_input)
        
        self.end_search_btn = QPushButton("도착지 조회")
        self.end_search_btn.clicked.connect(self.search_end_location)
        main_layout.addWidget(self.end_search_btn)
        
        self.end_results_list = QListWidget()
        self.end_results_list.itemClicked.connect(self.select_end_location)
        main_layout.addWidget(self.end_results_list)
        
        self.end_selected_label = QLabel("")
        main_layout.addWidget(self.end_selected_label)
        
        calc_btn = QPushButton("거리 계산")
        calc_btn.clicked.connect(self.calculate_distance)
        main_layout.addWidget(calc_btn)
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        main_layout.addWidget(self.result_text)
        
        self.map_link_btn = QPushButton("지도에서 보기")
        self.map_link_btn.clicked.connect(self.open_map)
        self.map_link_btn.setEnabled(False)
        main_layout.addWidget(self.map_link_btn)
    
    def search_start_location(self):
        location = self.start_input.text().strip()
        if not location:
            QMessageBox.warning(self, "입력 오류", "출발지를 입력해주세요.")
            return
        
        self.start_results_list.clear()
        self.start_search_btn.setEnabled(False)
        
        self.geocoder_thread = GeocoderThread(location)
        self.geocoder_thread.result_found.connect(self.display_start_results)
        self.geocoder_thread.error_occurred.connect(self.handle_search_error)
        self.geocoder_thread.start()
    
    def search_end_location(self):
        location = self.end_input.text().strip()
        if not location:
            QMessageBox.warning(self, "입력 오류", "도착지를 입력해주세요.")
            return
        
        self.end_results_list.clear()
        self.end_search_btn.setEnabled(False)
        
        self.geocoder_thread = GeocoderThread(location)
        self.geocoder_thread.result_found.connect(self.display_end_results)
        self.geocoder_thread.error_occurred.connect(self.handle_search_error)
        self.geocoder_thread.start()
    
    def display_start_results(self, results):
        self.start_results_list.clear()
        for result in results:
            display_name = result.get('display_name', 'Unknown')
            item = QListWidgetItem(display_name)
            item.setData(Qt.UserRole, result)
            self.start_results_list.addItem(item)
        self.start_search_btn.setEnabled(True)
    
    def display_end_results(self, results):
        self.end_results_list.clear()
        for result in results:
            display_name = result.get('display_name', 'Unknown')
            item = QListWidgetItem(display_name)
            item.setData(Qt.UserRole, result)
            self.end_results_list.addItem(item)
        self.end_search_btn.setEnabled(True)
    
    def handle_search_error(self, error_msg):
        QMessageBox.critical(self, "오류", error_msg)
        self.start_search_btn.setEnabled(True)
        self.end_search_btn.setEnabled(True)
    
    def select_start_location(self, item):
        self.start_location = item.data(Qt.UserRole)
        display_text = self.start_location.get('display_name', 'Unknown')
        self.start_selected_label.setText(f"✓ {display_text[:40]}...")
        self.start_results_list.clear()
    
    def select_end_location(self, item):
        self.end_location = item.data(Qt.UserRole)
        display_text = self.end_location.get('display_name', 'Unknown')
        self.end_selected_label.setText(f"✓ {display_text[:40]}...")
        self.end_results_list.clear()
    
    def haversine(self, lon1, lat1, lon2, lat2):
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371
        return c * r
    
    def calculate_distance(self):
        if not self.start_location or not self.end_location:
            QMessageBox.warning(self, "입력 오류", "출발지와 도착지를 모두 선택해주세요.")
            return
        
        try:
            start_lat = float(self.start_location['lat'])
            start_lon = float(self.start_location['lon'])
            end_lat = float(self.end_location['lat'])
            end_lon = float(self.end_location['lon'])
            
            distance = self.haversine(start_lon, start_lat, end_lon, end_lat)
            
            result_text = (
                f"출발지: {self.start_location['display_name']}\n\n"
                f"도착지: {self.end_location['display_name']}\n\n"
                f"총거리: {distance:.2f} km\n"
            )
            
            self.result_text.setText(result_text)
            self.map_link_btn.setEnabled(True)
            self.current_start_lat = start_lat
            self.current_start_lon = start_lon
            self.current_end_lat = end_lat
            self.current_end_lon = end_lon
            
        except Exception as e:
            QMessageBox.critical(self, "계산 오류", f"거리 계산 중 오류 발생: {str(e)}")
    
    def open_map(self):
        if not hasattr(self, 'current_start_lat'):
            QMessageBox.warning(self, "오류", "먼저 거리를 계산해주세요.")
            return
        
        mid_lat = (self.current_start_lat + self.current_end_lat) / 2
        mid_lon = (self.current_start_lon + self.current_end_lon) / 2
        
        map_url = f"https://www.openstreetmap.org/?mlat={mid_lat}&mlon={mid_lon}&zoom=11&layers=M"
        webbrowser.open(map_url)

def main():
    app = QApplication(sys.argv)
    window = DistanceMeasureApp()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
