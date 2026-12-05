// ===== مؤقت جلسة الدراسة =====
(function () {
    'use strict';

    var hoursInput = document.getElementById('hours');
    var minutesInput = document.getElementById('minutes');
    var subjectSelect = document.getElementById('subject_id');
    var actualInput = document.getElementById('actual_minutes');
    var display = document.getElementById('timerDisplay');
    var status = document.getElementById('timerStatus');
    var subjectLabel = document.getElementById('timerSubject');
    var btnStart = document.getElementById('btnStart');
    var btnPause = document.getElementById('btnPause');
    var btnResume = document.getElementById('btnResume');
    var btnFinish = document.getElementById('btnFinish');
    var setupForm = document.getElementById('setupForm');

    if (!display || !btnStart) return;

    var totalSeconds = 0;
    var remainingSeconds = 0;
    var timerId = null;
    var running = false;

    function pad(n) {
        return (n < 10 ? '0' : '') + n;
    }

    function render() {
        var h = Math.floor(remainingSeconds / 3600);
        var m = Math.floor((remainingSeconds % 3600) / 60);
        var s = remainingSeconds % 60;
        if (h > 0) {
            display.textContent = h + ':' + pad(m) + ':' + pad(s);
        } else {
            display.textContent = pad(m) + ':' + pad(s);
        }
    }

    function setButtons() {
        btnStart.disabled = running || remainingSeconds === 0;
        btnPause.disabled = !running;
        btnResume.disabled = running || remainingSeconds === 0 || totalSeconds === 0;
        btnFinish.disabled = totalSeconds === 0;
    }

    function setStatus(text, cls) {
        status.textContent = text;
        display.classList.remove('running', 'paused', 'done');
        if (cls) display.classList.add(cls);
    }

    function updateSubjectLabel() {
        if (subjectSelect && subjectSelect.value) {
            var opt = subjectSelect.options[subjectSelect.selectedIndex];
            subjectLabel.textContent = '📚 ' + opt.textContent;
        } else {
            subjectLabel.textContent = 'لم تختر مادة بعد';
        }
    }

    function plannedMinutes() {
        var h = parseInt(hoursInput && hoursInput.value, 10) || 0;
        var m = parseInt(minutesInput && minutesInput.value, 10) || 0;
        return h * 60 + m;
    }

    function loadFromInputs() {
        var mins = plannedMinutes();
        if (mins < 1) mins = 1;
        if (mins > 24 * 60) mins = 24 * 60;
        totalSeconds = mins * 60;
        remainingSeconds = totalSeconds;
        render();
        setStatus('جاهز للبدء', '');
        setButtons();
    }

    function tick() {
        if (remainingSeconds > 0) {
            remainingSeconds -= 1;
            render();
        }
        if (remainingSeconds === 0) {
            stopTimer();
            setStatus('انتهى الوقت! اضغط «إنهاء وحفظ»', 'done');
            setButtons();
        }
    }

    function stopTimer() {
        if (timerId !== null) {
            clearInterval(timerId);
            timerId = null;
        }
        running = false;
    }

    btnStart.addEventListener('click', function () {
        var mins = plannedMinutes();
        if (mins < 1) {
            setStatus('أدخل مدة صحيحة أكبر من صفر', '');
            return;
        }
        if (mins > 24 * 60) {
            setStatus('الحد الأقصى 24 ساعة', '');
            return;
        }
        loadFromInputs();
        running = true;
        setStatus('جلسة الدراسة جارية...', 'running');
        setButtons();
        timerId = setInterval(tick, 1000);
    });

    btnPause.addEventListener('click', function () {
        if (!running) return;
        stopTimer();
        setStatus('الجلسة متوقفة مؤقتاً', 'paused');
        setButtons();
    });

    btnResume.addEventListener('click', function () {
        if (running || remainingSeconds === 0) return;
        running = true;
        setStatus('تم استئناف الجلسة...', 'running');
        setButtons();
        timerId = setInterval(tick, 1000);
    });

    btnFinish.addEventListener('click', function () {
        stopTimer();
        var elapsedSeconds = totalSeconds - remainingSeconds;
        var elapsedMinutes = Math.round(elapsedSeconds / 60);
        if (elapsedMinutes < 1 && remainingSeconds < totalSeconds) {
            elapsedMinutes = 1;
        }
        if (actualInput) {
            actualInput.value = elapsedMinutes;
        }
        setStatus('تم تسجيل ' + elapsedMinutes + ' دقيقة. اضغط «حفظ الجلسة»', 'done');
        setButtons();
    });

    [hoursInput, minutesInput].forEach(function (el) {
        if (el) el.addEventListener('change', function () {
            if (!running) loadFromInputs();
        });
    });

    if (subjectSelect) {
        subjectSelect.addEventListener('change', updateSubjectLabel);
    }

    document.querySelectorAll('.preset').forEach(function (btn) {
        btn.addEventListener('click', function () {
            if (running) return;
            minutesInput.value = btn.getAttribute('data-minutes');
            hoursInput.value = 0;
            loadFromInputs();
        });
    });

    loadFromInputs();
    updateSubjectLabel();
})();
