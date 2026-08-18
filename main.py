# This is a sample Python script.

# Press ⌃R to execute it or replace it with your code.
# Press Double ⇧ to search everywhere for classes, files, tool windows, actions, and settings.


from Simulation import Simulation

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    Sim = Simulation()
    dispatch_results = Sim.execute_dispatch("location_network.csv", "calls.csv", "call_priority.csv", "ambulance.csv")
