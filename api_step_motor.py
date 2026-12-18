#Author: Benjamin Pyatski
#Company: Chory Lab

import os
from flask import Flask, render_template, request, jsonify
import RPi.GPIO as GPIO
import time
from flask_caching import Cache
import redis
import A4988    

print(__name__)
app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), 'templates'))
app.config['CACHE_TYPE'] = 'RedisCache' 
cache = Cache(app)

bool_to_string = {True:'True', False: 'False'}
string_to_bool = {'True':True, 'False': False, None: None}

################################
# RPi and Motor Pre-allocations
################################

#GPIO.setmode(GPIO.BOARD)

#define GPIO pins
direction= 22 # Direction (DIR) GPIO Pin
step = 23 # Step GPIO Pin
EN_pin = 24# enable pin (LOW to enable)

# Declare a instance of class pass GPIO pins numbers and the motor type
my_motor = A4988.A4988Nema(direction, step, (11,9,10), "A4988", cache)    

GPIO.setup(EN_pin,GPIO.OUT,initial=GPIO.HIGH) # enable pin as output, driver off until a move

# Step modes a request may ask for (form field step_mode), and how many steps
# make one motor revolution in each. step_num, step_delay, ramp_steps,
# start_delay and the steps reported back all count steps of the requested
# mode. The A4988 sets the mode from MS1, MS2 and MS3, which must be wired to
# GPIO 11, 9 and 10 (pins 23, 21 and 19); with them unwired it full-steps
# whatever is asked, and every move doubles.
# A DM542 ignores the MS pins and takes its pulses/rev from its DIP switches,
# so only the mode whose STEPS_PER_REV matches the DIP setting moves correctly.
STEPS_PER_REV = {'Full': 200, 'Half': 400, '1/4': 800, '1/8': 1600, '1/16': 3200}

# Used when a request leaves step_mode out, including Go Left / Go Right from
# the Hamilton. 1/8 is much smoother and quieter than half-stepping.
DEFAULT_STEP_MODE = '1/8'

# Defaults for the other fields, in revolutions so that they hold in any mode.
# 5 rev/s is a 0.0000625 s step_delay in 1/8 mode: a full trip takes about 20 s.
# Measured switch to switch on the rail, without a ramp, six trips agreed to
# within 0.15%, so no steps are being lost at this speed.
DEFAULT_SPEED_RPS = 5.0
DEFAULT_START_RPS = 0.125  # ramp starting speed, used only when ramp_steps > 0

# A full trip between the limit switches measures 98.1 revolutions (157,000
# steps in 1/8 mode). Measure it again, and update the three limits below, if
# the rail, its screw or a switch mount changes.
#
# Go Left / Go Right drive until the limit switch at that end is pressed. This
# is only how far a move may go before giving up, about twice a full trip.
MAX_TRAVEL_REVS = 190
# A move that starts on one switch and stops on the other in less than this did
# not really arrive: a loose or noisy switch wire reads as a press, and a loose
# MS wire changes the step size. Either would report success in the wrong place.
MIN_FULL_TRIP_REVS = 95.5
# A full trip longer than this still arrived, but is losing steps on the way.
WARN_FULL_TRIP_REVS = 101.5


def delay_for_speed(revs_per_sec, step_mode):
    """ step_delay giving `revs_per_sec`. The delay is applied to both the
    high and the low phase of each pulse, so one step takes 2 * step_delay. """
    return 1.0 / (2 * revs_per_sec * STEPS_PER_REV[step_mode])

# HTTP status for each way a move can fail
FAILURE_STATUS = {
    'busy': 409,
    A4988.STOPPED: 409,
    A4988.COMPLETED: 500,  # used every step without reaching the switch
    A4988.SWITCH_FAULT: 500,
    A4988.ERROR: 500,
    'early_left': 500,   # the switch tripped too soon after leaving the other
    'early_right': 500,
}

cache.set('motor_stop', 'False')
# Redis persists across restarts, so clearing this only on a fresh cache meant
# a server killed mid-move left it 'True' for good and rejected every later
# move as busy. Clear it on every start, like motor_stop above.
cache.set('motor_moving', 'False')

opened_page = cache.get('has_opened_page')
if opened_page == None:
    cache.set('has_opened_page', 'True')

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if request.form.get('stop_motor') == 'Stop Motor':
            cache.set('motor_stop', 'True')
            return render_template('buttons.html')
            
        #dropbox
        try:
            direction = string_to_bool[request.form['direction']]
        except:
            direction = True
    
        # Every count and delay below is in steps of this mode
        step_mode = request.form.get('step_mode') or DEFAULT_STEP_MODE
        if step_mode not in STEPS_PER_REV:
            message = 'Unknown step_mode {!r}: use one of {}'.format(
                step_mode, ', '.join(STEPS_PER_REV))
            return render_template('buttons.html', message=message), 400

        #hit boxes
        try:
            step_num = int(request.form['step_num'])
        except:
            step_num = MAX_TRAVEL_REVS * STEPS_PER_REV[step_mode]
        try:
            step_delay = float(request.form['step_delay'])
        except:
            step_delay = delay_for_speed(DEFAULT_SPEED_RPS, step_mode)
        try:
            ramp_steps = int(request.form['ramp_steps'])
        except:
            ramp_steps = 0  # no ramp: start at full speed
        try:
            start_delay = float(request.form['start_delay'])
        except:
            start_delay = delay_for_speed(DEFAULT_START_RPS, step_mode)

        move = (step_mode, step_num, step_delay, ramp_steps, start_delay)

        #go left till end button
        if request.get_data() == b'go_left':
            return as_json(*travel_to_end(False, *move))
        if request.form.get('go_left') == 'Go Left':
            return show(*travel_to_end(False, *move))

        #go right till end button
        if request.get_data() == b'go_right':
            return as_json(*travel_to_end(True, *move))
        if request.form.get('go_right') == "Go Right":
            return show(*travel_to_end(True, *move))

        #button: a set number of steps, still stopping at a limit switch
        if request.form.get('run_motor') == 'Run Motor':
            outcome = move_test(direction, *move)
            if outcome['result'] in (A4988.COMPLETED, A4988.LIMIT):
                return show(outcome, 200)
            return show(outcome, FAILURE_STATUS[outcome['result']])
        
    elif request.method == 'GET':        
        return render_template('buttons.html')            

def travel_to_end(clockwise, step_mode, step_num, step_delay, ramp_steps, start_delay):
    """ Drive to the end of the rail. Succeeds only when that end's limit
    switch confirms the cart arrived. Returns (body, http_status). """
    end = 'right' if clockwise else 'left'
    full_trip = A4988.at_limit(A4988.LIMIT_PIN[not clockwise])  # leaving the other switch
    outcome = move_test(clockwise, step_mode, step_num, step_delay, ramp_steps, start_delay)
    if outcome['result'] == A4988.LIMIT:
        revs = outcome['steps'] / STEPS_PER_REV[step_mode]
        if full_trip and revs < MIN_FULL_TRIP_REVS:
            print("{} switch tripped after only {:.1f} revolutions: check the switch "
                  "and MS wiring".format(end, revs))
            outcome['result'] = 'early_' + end
            return outcome, FAILURE_STATUS[outcome['result']]
        if full_trip and revs > WARN_FULL_TRIP_REVS:
            print("WARNING: full trip took {:.1f} revolutions: the motor is losing "
                  "steps".format(revs))
        outcome['result'] = 'reached_' + end
        return outcome, 200
    if outcome['result'] == A4988.COMPLETED:
        outcome['result'] = 'short_of_' + end
    return outcome, FAILURE_STATUS.get(outcome['result'], 500)

def as_json(outcome, http_status):
    return jsonify(outcome), http_status

def show(outcome, http_status):
    message = 'Move {}: {} steps ({})'.format(
        outcome['result'], outcome['steps'], outcome['step_mode'])
    return render_template('buttons.html', message=message), http_status

@app.route('/status')
def status():
    state = cache.get('motor_moving')
    return state

@app.route('/position')
def position():
    return jsonify(moving=string_to_bool[cache.get('motor_moving')] is True,
                   at_left=A4988.at_limit(A4988.LIMIT_LEFT_PIN),
                   at_right=A4988.at_limit(A4988.LIMIT_RIGHT_PIN))

@app.route('/move_test')
def move_test(direction, step_mode, step_num, step_delay, ramp_steps, start_delay):
    motor_moving = string_to_bool[cache.get('motor_moving')]
        
    if motor_moving:
        return {'result': 'busy', 'steps': 0, 'step_mode': step_mode}
    else:
        cache.set('motor_moving', 'True')
        # A Stop pressed while idle would otherwise cancel this move at once
        cache.set('motor_stop', 'False')
        ###########################
        # Actual motor control
        ###########################
        #
        GPIO.output(EN_pin,GPIO.LOW) # pull enable to low to enable motor
        
        print("running motor")
        result, steps = my_motor.motor_go(direction, # True=Clockwise, False=Counter-Clockwise
                        step_mode, # Step type (Full,Half,1/4,1/8,1/16)
                        step_num, # number of steps
                        step_delay, # delay per pulse phase [sec]
                        True, # True = print verbose output
                        .05, # initial delay [sec]
                        ramp_steps, start_delay)
        GPIO.output(EN_pin,GPIO.HIGH)
        
        cache.set('motor_moving', 'False')
        print("move ended: {} after {} {} steps".format(result, steps, step_mode))
        
        return {'result': result, 'steps': steps, 'step_mode': step_mode}
    
if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)

