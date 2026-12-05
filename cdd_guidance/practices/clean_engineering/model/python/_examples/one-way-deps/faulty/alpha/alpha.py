from example.beta.beta import Beta


class Alpha:
    def ping(self):
        return Beta().pong()
