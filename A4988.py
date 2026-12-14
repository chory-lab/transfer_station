#Author: Benjamin Pyatski
#Company: Chory Lab

import math
import sys
import time
import RPi.GPIO as GPIO
import redis

GPIO.setmode(GPIO.BCM)

# Use commented out only in even microswitch are connected to GPIO pins 4 and 17
# switch_pin = 4 #microswitch pin
# GPIO.setup(switch_pin, GPIO.IN) #set switch as input

# switch_pin_2 = 17
# GPIO.setup(switch_pin_2, GPIO.IN)

string_to_bool = {'True':True, 'False': False, None: None}

class StopMotorInterrupt(Exception):
    """ Stop the motor """
    pass

class A4988Nema(object):
    """ Class to control a Nema bi-polar stepper motor with a A4988 also tested with DRV8825"""
    def __init__(self, direction_pin, step_pin, mode_pins, motor_type, cache):
        """ class init method 3 inputs
        (1) direction type=int , help=GPIO pin connected to DIR pin of IC
        (2) step_pin type=int , help=GPIO pin connected to STEP of IC
        (3) mode_pins type=tuple of 3 ints, help=GPIO pins connected to
        Microstep Resolution pins MS1-MS3 of IC, can be set to (-1,-1,-1) to turn off
        GPIO resolution.
        (4) motor_type type=string, help=Type of motor two options: A4988 or DRV8825
        """
        self.motor_type = motor_type
        self.direction_pin = direction_pin
        self.step_pin = step_pin
        self.cache = cache

        if mode_pins[0] != -1:
            self.mode_pins = mode_pins
        else:
            self.mode_pins = False

        self.stop_motor = False
        GPIO.setwarnings(False)

    def motor_stop(self):
        """ Stop the motor """
        self.stop_motor = True

    def resolution_set(self, steptype):
        """ method to calculate step resolution
        based on motor type and steptype"""
        if self.motor_type == "A4988":
            resolution = {'Full': (0, 0, 0),
                          'Half': (1, 0, 0),
                          '1/4': (0, 1, 0),
                          '1/8': (1, 1, 0),
                          '1/16': (1, 1, 1)}
        elif self.motor_type == "DRV8825":
            resolution = {'Full': (0, 0, 0),
                          'Half': (1, 0, 0),
                          '1/4': (0, 1, 0),
                          '1/8': (1, 1, 0),
                          '1/16': (0, 0, 1),
                          '1/32': (1, 0, 1)}
        elif self.motor_type == "LV8729":
            resolution = {'Full': (0, 0, 0),
                          'Half': (1, 0, 0),
                          '1/4': (0, 1, 0),
                          '1/8': (1, 1, 0),
                          '1/16': (0, 0, 1),
                          '1/32': (1, 0, 1),
                          '1/64': (0, 1, 1),
                          '1/128': (1, 1, 1)}
        else:
            print("Error invalid motor_type: {}".format(self.motor_type))
            quit()

        # error check stepmode
        if steptype in resolution:
            pass
        else:
            print("Error invalid steptype: {}".format(steptype))
            quit()

        if self.mode_pins != False:
            GPIO.output(self.mode_pins, resolution[steptype])

    def motor_go(self, clockwise=False, steptype="Full",
                 steps=200, stepdelay=.005, verbose=False, initdelay=.05,
                 ramp_steps=0, start_delay=0.01):
        """ motor_go,  moves stepper motor based on 6 inputs

         (1) clockwise, type=bool default=False
         help="Turn stepper counterclockwise"
         (2) steptype, type=string , default=Full help= type of drive to
         step motor 5 options
            (Full, Half, 1/4, 1/8, 1/16) 1/32 for DRV8825 only 1/64 1/128 for LV8729 only
         (3) steps, type=int, default=200, help=Number of steps sequence's
         to execute. Default is one revolution , 200 in Full mode.
         (4) stepdelay, type=float, default=0.05, help=Time to wait
         (in seconds) between steps.
         (5) verbose, type=bool  type=bool default=False
         help="Write pin actions",
         (6) initdelay, type=float, default=1mS, help= Intial delay after
         GPIO pins initialized but before motor is moved.
         (7) ramp_steps, type=int, default=0 (no ramp), help=Steps spent
         accelerating from start_delay up to stepdelay, and the same number
         decelerating at the end (a trapezoidal profile at constant
         acceleration). Capped at half the move.
         (8) start_delay, type=float, default=0.01, help=Step delay at the
         start and end of a ramped move; must be larger than stepdelay.

        """
        n_ramp = min(ramp_steps, steps // 2)
        ramped = n_ramp > 0 and start_delay > stepdelay
        v0_sq = (1.0 / start_delay) ** 2
        v1_sq = (1.0 / stepdelay) ** 2

        def delay_for(i):
            if not ramped:
                return stepdelay
            k = min(i, steps - 1 - i)  # steps from the nearer end of the move
            if k >= n_ramp:
                return stepdelay
            # constant acceleration: v^2 grows linearly with distance
            return 1.0 / math.sqrt(v0_sq + (v1_sq - v0_sq) * k / n_ramp)

        # setup GPIO
        GPIO.setup(self.direction_pin, GPIO.OUT)
        GPIO.setup(self.step_pin, GPIO.OUT)
        GPIO.output(self.direction_pin, clockwise)
        if self.mode_pins != False:
            GPIO.setup(self.mode_pins, GPIO.OUT)

        try:
            # dict resolution
            self.resolution_set(steptype)
            time.sleep(initdelay)
            
            #not(string_to_bool[r.get('motor_stop')]) and 
            for i in range(steps):
                stop_motor = string_to_bool[self.cache.get('motor_stop')]

                #use commented out only in event switch is wired up to GPIO pins 4 and 17
                #if(GPIO.input(4) == 0 and GPIO.input(17) == 0 and stop_motor != True):
                
                if(stop_motor != True):
                    d = delay_for(i)
                    GPIO.output(self.step_pin, True)
                    time.sleep(d)
                    GPIO.output(self.step_pin, False)
                    time.sleep(d)
                    if verbose:
                        print("Step count {}".format(i+1), end="\r", flush=True)
                else:
                    self.cache.set('motor_stop', 'False')
                    raise StopMotorInterrupt

        except KeyboardInterrupt:
            print("User Keyboard Interrupt : RpiMotorLib:")
        except StopMotorInterrupt:
            print("Stop Motor Interrupt : RpiMotorLib: ")
        except Exception as motor_error:
            print(sys.exc_info()[0])
            print(motor_error)
            print("RpiMotorLib  : Unexpected error:")
        else:
            # print report status
            if verbose:
                print("\nRpiMotorLib, Motor Run finished, Details:.\n")
                print("Motor type = {}".format(self.motor_type))
                print("Clockwise = {}".format(clockwise))
                print("Step Type = {}".format(steptype))
                print("Number of steps = {}".format(steps))
                print("Step Delay = {}".format(stepdelay))
                print("Intial delay = {}".format(initdelay))
                print("Size of turn in degrees = {}"
                      .format(degree_calc(steps, steptype)))
        finally:
            # cleanup
            GPIO.output(self.step_pin, False)
            GPIO.output(self.direction_pin, False)
            if self.mode_pins != False:
                for pin in self.mode_pins:
                    GPIO.output(pin, False)
                    
def degree_calc(steps, steptype):
    """ calculate and returns size of turn in degree
    , passed number of steps and steptype"""
    degree_value = {'Full': 1.8,
                    'Half': 0.9,
                    '1/4': .45,
                    '1/8': .225,
                    '1/16': 0.1125,
                    '1/32': 0.05625,
                    '1/64': 0.028125,
                    '1/128': 0.0140625}
    degree_value = (steps*degree_value[steptype])
    return degree_value
