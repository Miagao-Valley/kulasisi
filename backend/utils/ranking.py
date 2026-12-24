from django.db.models import F, FloatField, Func, Value
from django.db.models.functions import Abs, Cast, Greatest, Log, Sign

DECAY_FACTOR = 45000  # Decay factor (~12.5 hours)


class EpochSeconds(Func):
    """Seconds between the Unix epoch and a datetime."""

    output_field = FloatField()
    template = "CAST(EXTRACT(EPOCH FROM %(expressions)s) AS double precision)"

    def as_sqlite(self, compiler, connection, **extra_context):
        return self.as_sql(
            compiler,
            connection,
            template="CAST(strftime('%%%%s', %(expressions)s) AS REAL)",
            **extra_context,
        )


def hot_score(votes, created_at):
    """
    Expression for the hot ranking score based on net votes and the post's age.
    A logarithmic scale is used for the votes, so the first ones count the most.

    This implementation is based on Reddit's "hot" ranking algorithm.
    Source: https://medium.com/hacking-and-gonzo/how-reddit-ranking-algorithms-work-ef111e33d0d9
    """
    magnitude = Cast(Greatest(Abs(F(votes)), Value(1)), FloatField())
    order = Cast(Log(Value(10.0), magnitude), FloatField())
    sign = Cast(Sign(F(votes)), FloatField())
    return sign * order + EpochSeconds(F(created_at)) / Value(float(DECAY_FACTOR))
