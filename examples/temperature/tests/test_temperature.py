import unittest

import grpc

from server import messages, rpc, serve


class TemperatureTest(unittest.TestCase):
    def setUp(self):
        server, endpoint = serve()
        self.addCleanup(lambda: server.stop(0).wait())
        channel = grpc.insecure_channel(endpoint)
        self.addCleanup(channel.close)
        self.client = rpc.RobonixServiceTemperatureConvertStub(channel)

    def test_convert(self):
        for celsius, fahrenheit in [(0, 32), (100, 212), (-40, -40)]:
            with self.subTest(celsius=celsius):
                request = messages.Convert_Request(input=messages.Celsius(value=celsius))
                response = self.client.Convert(request, timeout=3)
                self.assertAlmostEqual(response.output.value, fahrenheit)

    def test_missing_input(self):
        with self.assertRaises(grpc.RpcError) as caught:
            self.client.Convert(messages.Convert_Request(), timeout=3)
        self.assertEqual(caught.exception.code(), grpc.StatusCode.INVALID_ARGUMENT)
