import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from arm import Arm, Fault, IDS, sms_sts
from jog import snapshot, interact


class Tests(unittest.TestCase):
    def setUp(self):
        self.bus = sms_sts(None)
        self.p = self.bus.packet = Mock()
        self.p.ping.return_value = (777, 0, 0)
        self.torque = 1
        self.p.read1ByteTxRx.side_effect = lambda p,i,a: (self.torque if a==40 else 0,0,0)
        self.reg = {9:0, 11:4095, 56:2000, 42:0}
        self.p.read2ByteTxRx.side_effect = lambda p,i,a: (self.reg[a],0,0)
        def write(p,i,a,n,data):
            self.reg[42] = data[1]+256*data[2]
            return 0,0
        self.p.writeTxRx.side_effect = write
        def enable(p,i,a,t):
            self.torque = t
            return 0,0
        self.p.write1ByteTxRx.side_effect = enable
        self.arm = Arm(self.bus)
        self.arm.ready = True

    def no_write(self):
        self.p.writeTxRx.assert_not_called()
        self.p.write1ByteTxRx.assert_not_called()

    def test_scan(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(self.arm.scan(20),set(range(1,21)))
        self.no_write()

    def test_missing(self):
        for ids in (set(),{1},{1,2,4,5,6}):
            self.p.ping.side_effect = lambda p,i: (777,0 if i in ids else -6,0)
            with redirect_stdout(io.StringIO()) as out:
                self.arm.scan()
            if ids == {1}:
                self.assertIn("Chỉ thấy ID 1",out.getvalue())
            self.assertRaises(Fault,self.arm.command,1,"t")
        self.no_write()

    def test_packet(self):
        self.arm.command(2,"+")
        self.p.writeTxRx.assert_called_once_with(None,2,41,7,[50,2,8,0,0,144,1])

    def test_fresh(self):
        self.bus.ReadPos = Mock(side_effect=[1000,1200])
        self.arm.command(1,"-")
        self.assertEqual(self.reg[42],1150)

    def test_limits(self):
        for pos,key,target in [(4090,"+",4095),(19,"-",0)]:
            self.reg[56] = pos
            self.arm.command(3,key)
            self.assertEqual(self.reg[42],target)
        self.reg[11],self.reg[56] = 3000,2990
        self.arm.command(1,"+")
        self.assertEqual(self.reg[42],3000)

    def test_torque(self):
        self.arm.command(2,"f")
        self.assertEqual(self.torque,0)
        self.assertIn("THẢ",snapshot(self.arm,IDS,2)[1])
        self.arm.command(2,"t")
        self.assertEqual((self.torque,self.reg[42]),(1,2000))
        self.assertEqual([m[0] for m in self.p.method_calls if m[0].startswith("write")],
                         ["write1ByteTxRx","writeTxRx","write1ByteTxRx"])

    def test_moving(self):
        self.torque = 0
        self.bus.ReadPos = Mock(side_effect=[2000,2020])
        self.assertRaises(Fault,self.arm.command,1,"t")
        self.p.write1ByteTxRx.assert_not_called()

    def test_invalid(self):
        for value in [4096,-1]:
            self.reg[56] = value
            self.arm.ready = True
            self.assertRaises(Fault,self.arm.command,1,"+")
        self.no_write()

    def test_timeout(self):
        self.p.read2ByteTxRx.side_effect = lambda *args: (0,-6,0)
        self.assertRaises(Fault,self.arm.command,1,"+")
        self.assertFalse(self.arm.ready)
        self.no_write()

    def test_wrong_mode(self):
        self.p.read1ByteTxRx.side_effect = lambda *args: (1,0,0)
        self.assertRaises(Fault,self.arm.command,1,"+")
        self.no_write()

    def test_off(self):
        self.torque = 0
        self.assertRaises(Fault,self.arm.command,1,"-")
        self.no_write()

    def play(self, *keys):
        with patch("jog.Keyboard") as keyboard, patch("jog.os.system"), \
             patch("jog.sys.stdin.isatty",return_value=True), \
             patch("jog.sys.stdout.isatty",return_value=True), patch("builtins.print"):
            keyboard.return_value.poll.side_effect = [*keys, "q"]
            interact(self.arm,"test",IDS)

    def test_arrows(self):
        self.play("down","right","up","left")
        self.assertEqual([(x.args[1],x.args[4]) for x in self.p.writeTxRx.call_args_list],
                         [(2,[50,2,8,0,0,144,1]),(1,[50,158,7,0,0,144,1])])

    def test_grip(self):
        self.play("down","space","release","right")
        self.assertEqual([(x.args[1],x.args[4][1]) for x in self.p.writeTxRx.call_args_list],
                         [(6,188),(6,228),(2,2)])

    def test_reverse(self):
        self.play("g","space","release")
        self.assertEqual([x.args[4][1] for x in self.p.writeTxRx.call_args_list],[228,188])

    def test_disabled_grip(self):
        self.torque = 0
        self.play("space","release")
        self.no_write()
        self.assertTrue(self.arm.ready)

    def test_confirm(self):
        self.play("f","esc","enter","f","down","enter")
        self.no_write()
        self.play("f","enter")
        self.p.write1ByteTxRx.assert_called_once_with(None,1,40,0)

    def test_pressed(self):
        from console_keys import Keyboard, Event
        k = Keyboard.__new__(Keyboard)
        k.held = set()
        def press(vk,down=1,flags=0):
            return k.decode(Event(kind=1,down=down,vk=vk,flags=flags))
        self.assertEqual(press(32,flags=16),"release")
        self.assertIsNone(press(32))
        press(32,0)
        self.assertEqual(press(32),"space")
        self.assertEqual(press(39),"right")
        self.assertIsNone(press(39))
        self.assertIsNone(press(37,flags=8))
