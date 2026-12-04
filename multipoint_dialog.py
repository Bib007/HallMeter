"""Desktop wizard for CSV-based multipoint calibration."""
from __future__ import annotations

import csv
from PyQt6.QtCore import Qt, QTimer, QPointF, QUrl
from PyQt6.QtGui import QPainter, QPen, QColor, QFont, QDesktopServices
from PyQt6.QtWidgets import (QDialog, QLabel, QPushButton, QComboBox, QVBoxLayout,
                             QHBoxLayout, QFormLayout, QFileDialog, QSpinBox,
                             QCheckBox, QMessageBox, QWidget, QScrollArea, QFrame)
from multipoint import read_csv, phone_series, fit_calibration, MAX_SECONDS

ERRORS = {
    "CSV_TOO_LARGE": ("CSV-filen er for stor.", "The CSV file is too large."),
    "CSV_HEADER": ("CSV skal have en overskriftsrække og mindst to kolonner.", "CSV must have a header row and at least two columns."),
    "CSV_EMPTY": ("Ingen målinger i filen.", "No measurements in the file."),
    "CSV_COLUMNS": ("Vælg forskellige kolonner for tid, dato og niveau.", "Select distinct time, date and level columns."),
    "CSV_TIME": ("Tidsformatet kunne ikke læses.", "Could not read the timestamp format."),
    "TOO_FEW_ROWS": ("Mindst 30 gyldige målinger kræves. Optag helst 2–10 minutter.", "At least 30 valid readings are required. Record for 2–10 minutes."),
    "NO_OVERLAP": ("Målingerne overlapper ikke tilstrækkeligt. Tjek tidsformatet, eller justér forskydningen.", "Insufficient overlap. Check the time format or adjust the offset."),
    "TOO_FEW_STABLE": ("For få stabile målepunkter. Hold hvert niveau i 10–15 sekunder.", "Too few stable samples. Hold each level for 10–15 seconds."),
    "LEVEL_SPAN": ("For lille niveauændring. Brug et større, behageligt lydspænd.", "Insufficient level range. Use a wider, comfortable sound range."),
    "LEVEL_COUNT": ("Brug mindst fire tydeligt forskellige lydniveauer.", "Use at least four distinct sound levels."),
    "BAD_SLOPE": ("Sammenhængen mellem signalerne er ikke plausibel. Tjek mixerens signalvej og automatisk gain.", "The relationship between signals is implausible. Check routing and automatic gain."),
}

STYLE = """
QDialog {background:#0d1520;color:#e5edf5;}
QLabel {color:#e5edf5;}
QFrame#section {background:#172231;border:1px solid #2c4054;border-radius:12px;}
QLabel#heading {font-size:22px;font-weight:700;color:#f1f6fc;}
QLabel#sectionTitle {font-size:15px;font-weight:700;color:#eaf1f7;}
QLabel#muted {color:#a5b7c8;}
QPushButton {background:#263b50;color:#eef6ff;border:1px solid #405a70;border-radius:7px;padding:8px 13px;font-weight:600;}
QPushButton:hover {background:#344f68;}
QPushButton#primary {background:#2dc79a;color:#08261f;border:none;}
QPushButton#primary:hover {background:#54dfb4;}
QPushButton:disabled {background:#202b36;color:#728393;border:1px solid #293847;}
QComboBox,QSpinBox {background:#101b28;color:#e5edf5;border:1px solid #3c5166;border-radius:6px;padding:6px;}
QCheckBox {color:#e5edf5;}
QScrollArea {border:none;background:#0d1520;}
"""

class ComparisonPlot(QWidget):
    def __init__(self):
        super().__init__()
        self.points = []
        self.setMinimumHeight(190)
    def set_points(self, points):
        self.points = points
        self.update()
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#101b28"))
        if not self.points:
            p.end()
            return
        w,h = self.width(),self.height()
        left,right,top,bottom = 42,w-16,15,h-26
        t0,t1 = self.points[0][0],self.points[-1][0]
        if t1 <= t0:
            p.end()
            return
        low = max(0, 10 * int(min(min(a,b) for _,a,b in self.points) // 10))
        high = min(110, 10 * (int(max(max(a,b) for _,a,b in self.points) // 10)+1))
        if high <= low:
            high = low+10
        def pos(t,y):
            return QPointF(left+(t-t0)*(right-left)/(t1-t0),
                           bottom-(y-low)*(bottom-top)/(high-low))
        p.setFont(QFont("Segoe UI",8))
        for value in range(int(low),int(high)+1,10):
            y=int(pos(t0,value).y())
            p.setPen(QPen(QColor("#2b4054"),1))
            p.drawLine(left,y,right,y)
            p.setPen(QColor("#a5b7c8"))
            p.drawText(2,y-7,left-5,14,Qt.AlignmentFlag.AlignRight,str(value))
        p.drawText(left,h-19,80,17,Qt.AlignmentFlag.AlignLeft,f"{t0} s")
        p.drawText(right-80,h-19,80,17,Qt.AlignmentFlag.AlignRight,f"{t1} s")
        for idx,color in ((1,"#61bbff"),(2,"#39d8a6")):
            p.setPen(QPen(QColor(color),2))
            previous=None
            for point in self.points:
                if previous is not None and point[0]-previous[0]<=2:
                    p.drawLine(pos(previous[0],previous[idx]),pos(point[0],point[idx]))
                previous=point
        p.end()


class MultipointDialog(QDialog):
    def __init__(self, main, icon, language):
        super().__init__(main)
        self.main = main
        self.language = language
        self.fit_result = None
        self.rows = []
        self.pc_rows = []
        self.headers = []
        self.setWindowIcon(icon)
        self.setWindowTitle("HallMeter · "+self.t("Flerpunktkalibrering","Multipoint calibration"))
        self.resize(690,780)
        self.setMinimumSize(500,500)
        self.setStyleSheet(STYLE)
        outer=QVBoxLayout(self)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        body=QWidget()
        layout=QVBoxLayout(body)
        layout.setContentsMargins(15,15,15,15)
        layout.setSpacing(12)
        title=QHBoxLayout()
        logo=QLabel();logo.setPixmap(icon.pixmap(48,48));title.addWidget(logo)
        head=QVBoxLayout()
        h=QLabel(self.t("Kalibreringsstudie","Calibration studio"));h.setObjectName("heading");head.addWidget(h)
        head.addWidget(QLabel(self.t("Flerpunktkalibrering · sammenlign PC og telefon","Multipoint calibration · compare PC and phone")))
        title.addLayout(head,1);layout.addLayout(title)
        layout.addWidget(self.label(self.t(
            "Placér telefonen ved en fast siddeplads. Afspil konstant regnlyd eller pink noise ved mikrofonen. Start begge målinger og skift mellem mindst 5 lydniveauer, 10–15 sekunder ad gangen. Hold salens mastervolumen fast.",
            "Place the phone at a fixed listening seat. Play steady rain sound or pink noise near the microphone. Start both measurements and vary at least 5 levels, holding each for 10–15 seconds. Keep the hall master volume fixed.")))
        s1, l1=self.section(self.t("1  ·  Optag PC-niveau","1  ·  Record PC levels"))
        self.record_status=self.label(self.t("Klar til måling","Ready to record"));l1.addWidget(self.record_status)
        row=QHBoxLayout()
        self.start_button=QPushButton(self.t("Start måling","Start recording"));self.start_button.setObjectName("primary")
        self.stop_button=QPushButton(self.t("Stop","Stop"));self.stop_button.setEnabled(False)
        self.export_button=QPushButton(self.t("Gem PC-log","Save PC log"));self.export_button.setEnabled(False)
        self.start_button.clicked.connect(self.start);self.stop_button.clicked.connect(self.stop);self.export_button.clicked.connect(self.export_pc)
        for b in (self.start_button,self.stop_button,self.export_button):row.addWidget(b)
        l1.addLayout(row);layout.addWidget(s1)
        s2,l2=self.section(self.t("2  ·  Importér telefonens CSV","2  ·  Import phone CSV"))
        self.file_button=QPushButton(self.t("Vælg CSV-fil…","Choose CSV file…"))
        self.file_button.clicked.connect(self.choose_file);l2.addWidget(self.file_button)
        self.file_status=self.label(self.t("Ingen fil valgt","No file selected"));self.file_status.setTextFormat(Qt.TextFormat.PlainText);l2.addWidget(self.file_status)
        form=QFormLayout()
        self.time_column=QComboBox();self.level_column=QComboBox();self.date_column=QComboBox()
        self.time_mode=QComboBox()
        for da,en,key in [
            ("Sekunder (forløbet tid eller Unix)","Seconds (elapsed or Unix)","seconds"),
            ("Millisekunder (forløbet tid eller Unix)","Milliseconds (elapsed or Unix)","milliseconds"),
            ("Dato og klokkeslæt / ISO","Date and time / ISO","datetime"),
            ("Klokkeslæt / HH:MM:SS","Time of day / HH:MM:SS","clock")]:
            self.time_mode.addItem(self.t(da,en),key)
        form.addRow(self.t("Tidskolonne","Time column"),self.time_column)
        form.addRow(self.t("Datokolonne (valgfri)","Date column (optional)"),self.date_column)
        form.addRow(self.t("Tidsformat","Time format"),self.time_mode)
        form.addRow(self.t("dB-kolonne (intervalniveau)","dB column (interval level)"),self.level_column)
        l2.addLayout(form)
        l2.addWidget(self.label(self.t("Brug løbende niveauer, fx LAeq pr. sekund eller Lp. Vælg ikke en kumulativ Leq, min/max eller en samlet sessionsrapport.","Use interval readings, e.g. one-second LAeq or Lp. Do not select cumulative Leq, min/max or a session summary.")))
        layout.addWidget(s2)
        s3,l3=self.section(self.t("3  ·  Sammenlign og godkend","3  ·  Compare and apply"))
        row=QHBoxLayout()
        self.auto=QCheckBox(self.t("Automatisk synkronisering","Automatic alignment"));self.auto.setChecked(True)
        self.offset=QSpinBox();self.offset.setRange(-300,300);self.offset.setSuffix(" s");self.offset.setEnabled(False)
        self.auto.toggled.connect(lambda checked:self.offset.setEnabled(not checked))
        row.addWidget(self.auto,1);row.addWidget(self.offset)
        l3.addLayout(row)
        self.analyze_button=QPushButton(self.t("Beregn kalibrering","Calculate calibration"));self.analyze_button.setObjectName("primary");self.analyze_button.clicked.connect(self.analyze);l3.addWidget(self.analyze_button)
        self.report=self.label(self.t("Optag og importér for at se resultatet.","Record and import to see the result."));l3.addWidget(self.report)
        self.plot=ComparisonPlot();l3.addWidget(self.plot)
        l3.addWidget(self.label(self.t("Blå: telefon · Grøn: beregnet HallMeter · X-akse: tid i sekunder","Blue: phone · Green: fitted HallMeter · X-axis: elapsed seconds")))
        row=QHBoxLayout()
        guide=QPushButton(self.t("Guide","Guide"));guide.clicked.connect(self.open_guide);row.addWidget(guide)
        self.apply_button=QPushButton(self.t("Gem kalibrering","Apply calibration"));self.apply_button.setObjectName("primary");self.apply_button.setEnabled(False);self.apply_button.clicked.connect(self.apply)
        row.addWidget(self.apply_button,1);l3.addLayout(row);layout.addWidget(s3)
        layout.addStretch();scroll.setWidget(body);outer.addWidget(scroll,1)
        close=QPushButton(self.t("Luk","Close"));close.clicked.connect(self.reject);outer.addWidget(close)
        for c in (self.time_column,self.level_column,self.date_column,self.time_mode):
            c.currentIndexChanged.connect(self.invalidate)
        self.offset.valueChanged.connect(self.invalidate);self.auto.toggled.connect(self.invalidate)
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(500)
        self.finished.connect(self.cleanup)

    def t(self,da,en):
        return en if self.language=="en" else da
    def label(self,text):
        lab=QLabel(text);lab.setWordWrap(True);lab.setObjectName("muted");return lab
    def section(self,text):
        frame=QFrame();frame.setObjectName("section")
        layout=QVBoxLayout(frame);layout.setContentsMargins(14,14,14,14)
        title=QLabel(text);title.setObjectName("sectionTitle");layout.addWidget(title)
        return frame,layout
    def invalidate(self,*args):
        self.fit_result=None;self.apply_button.setEnabled(False);self.plot.set_points([])
        self.report.setText(self.t("Beregn igen for at se resultatet.","Calculate again to see the result."))
    def start(self):
        if not self.main.connected:
            self.report.setText(self.t("Vælg et fungerende lydinput først.","Select a working audio input first."));return
        self.invalidate()
        self.pc_rows=[]
        self.main.recorder.start()
        self.start_button.setEnabled(False);self.stop_button.setEnabled(True);self.export_button.setEnabled(False)
        self.analyze_button.setEnabled(False);self.tick()
    def tick(self):
        r=self.main.recorder
        if r.active:
            if not self.main.connected:
                self.stop()
                self.record_status.setText(self.t("Lydinput afbrudt. Start en ny måling.","Audio input disconnected. Start a new recording."))
                self.pc_rows=[];self.export_button.setEnabled(False)
                return
            self.record_status.setText(self.t("Måler","Recording")+f" · {r.elapsed()} s / {MAX_SECONDS} s · {len(r.snapshot())} "+self.t("gyldige niveauer","valid levels"))
        elif self.stop_button.isEnabled():
            self.stop()
    def stop(self):
        self.pc_rows=self.main.recorder.stop()
        self.start_button.setEnabled(True);self.stop_button.setEnabled(False);self.export_button.setEnabled(bool(self.pc_rows));self.analyze_button.setEnabled(True)
        self.record_status.setText(self.t("Måling afsluttet","Recording complete")+f" · {len(self.pc_rows)} "+self.t("gyldige sekunder","valid seconds"))
    def export_pc(self):
        path,_=QFileDialog.getSaveFileName(self,self.t("Gem PC-log","Save PC log"),"HallMeter-levels.csv","CSV (*.csv)")
        if not path:return
        try:
            with open(path,"w",newline="",encoding="utf-8") as f:
                writer=csv.writer(f);writer.writerow(["timestamp_unix_s","dbfs"])
                writer.writerows(self.pc_rows)
        except OSError as exc:self.report.setText(str(exc))
    def choose_file(self):
        path,_=QFileDialog.getOpenFileName(self,self.t("Vælg telefonens målefil","Choose phone measurement file"),"","CSV / TXT (*.csv *.txt);;All files (*)")
        if not path:return
        self.invalidate()
        try:
            self.headers,self.rows=read_csv(path)
        except (ValueError,OSError) as exc:
            self.rows=[];self.report.setText(self.error(exc));return
        for combo in (self.time_column,self.level_column,self.date_column):combo.clear()
        self.date_column.addItem(self.t("Ingen","None"),-1)
        for i,name in enumerate(self.headers):
            for combo in (self.time_column,self.level_column,self.date_column):
                combo.addItem(name,i)
        lower=[h.lower() for h in self.headers]
        ti=next((i for i,h in enumerate(lower) if "timestamp" in h or "elapsed" in h),next((i for i,h in enumerate(lower) if "time" in h or "tid" in h),0))
        li=next((i for i,h in enumerate(lower) if i!=ti and ("laeq" in h or "db" in h or "level" in h or h.strip()=="lp")),1 if ti==0 else 0)
        self.time_column.setCurrentIndex(ti);self.level_column.setCurrentIndex(li)
        key="seconds";sample=self.rows[0][ti].strip()
        di=next((i for i,h in enumerate(lower) if i!=ti and h in ("date","dato")),-1)
        if di>=0 and ":" in sample:
            self.date_column.setCurrentIndex(di+1);key="datetime"
        elif "ms" in lower[ti] or "millisecond" in lower[ti]:
            key="milliseconds"
        elif ":" in sample:
            key="datetime" if ("-" in sample or "/" in sample or " " in sample) else "clock"
        self.time_mode.setCurrentIndex(self.time_mode.findData(key))
        from pathlib import Path
        self.file_status.setText(f"{Path(path).name} · {len(self.rows)} "+self.t("rækker","rows"))
    def error(self,exc):
        return self.t(*ERRORS[str(exc)]) if str(exc) in ERRORS else str(exc)
    def analyze(self):
        self.invalidate()
        if self.main.recorder.active:return
        if not self.rows or not self.pc_rows:
            self.report.setText(self.t("Optag PC-niveau og importér en telefonfil først.","Record PC levels and import a phone file first."));return
        try:
            r=fit_calibration(self.pc_rows,phone_series(self.rows,self.time_column.currentData(),self.level_column.currentData(),
                         self.time_mode.currentData(),self.date_column.currentData()),None if self.auto.isChecked() else self.offset.value())
        except (ValueError,TypeError) as exc:
            self.report.setText(self.error(exc));return
        self.fit_result=r;self.plot.set_points(r["preview"])
        self.report.setText(self.t("God sammenhæng – kontrollér grafen før du gemmer." if r["acceptable"] else "Kalibreringen er ikke god nok til at gemme.",
                                   "Good agreement – check the graph before applying." if r["acceptable"] else "The calibration is not reliable enough to apply.")+
                            f"\n{self.t('Tidsforskydning','Time offset')}: {r['lag']:+d} s · {self.t('Stabile målepar','Stable pairs')}: {r['stable_count']}/{r['matched_count']} · {self.t('Niveaubånd','Level bands')}: {r['bands']}\n"+
                            f"{self.t('Gennemsnitlig afvigelse','Mean absolute error')}: {r['mae']:.1f} dB · P90: {r['p90']:.1f} dB · r = {r['correlation']:.2f}"+
                            ("\n"+self.t("Tvetydig synkronisering. Kontrollér grafen, og vælg eventuelt manuel tidsforskydning.","Ambiguous alignment. Inspect the graph and, if needed, select a manual offset.") if r["ambiguous"] else ""))
        self.apply_button.setEnabled(r["acceptable"])
    def apply(self):
        if not self.fit_result or not self.fit_result["acceptable"]:return
        answer=QMessageBox.question(self,"HallMeter",self.t("Erstat den nuværende kalibrering med den beregnede? Test efterfølgende med normal tale.","Replace the current calibration with the calculated fit? Verify it with normal speech afterwards."))
        if answer==QMessageBox.StandardButton.Yes:
            self.main.set_calibration(self.fit_result["calibration"]);self.accept()
    def open_guide(self):
        url="https://github.com/Bib007/HallMeter/blob/feature/multipoint-calibration/docs/multipoint."+("en" if self.language=="en" else "da")+".md"
        QDesktopServices.openUrl(QUrl(url))
    def cleanup(self,*args):
        self.timer.stop()
        if self.main.recorder.active:self.main.recorder.stop()
