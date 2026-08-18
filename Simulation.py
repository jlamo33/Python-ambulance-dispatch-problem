import math
import os
import csv
import heapq
import time


class Simulation:

    # ---------------------------------------------------------
    # FUNCTION: Load a CSV file
    # ---------------------------------------------------------
    def load_data(self, filepath):
        # create an empty list to store data fields that will hold all the rows in file
        data = []

        with open(filepath, newline="") as csv_file:
            reader = csv.DictReader(csv_file)

            for row in reader:
                data.append(row)

        return data

    # ---------------------------------------------------------
    # FUNCTION: Builds the graph from the csv file
    # ---------------------------------------------------------
    def build_graph(self, route_graph):
        # dispatch graph
        network = {}

        # load graph file data from Location Network file
        graph_file = self.load_data(route_graph)

        for connections in graph_file:
            # ----------------
            # init keys for network rows
            start_station = connections["Start"]
            destination_station = connections["End"]
            # --------------

            if start_station not in network:
                # first time we see a start station we need to create a list to hold its neighbors
                network[start_station] = []

            if destination_station not in network:
                network[destination_station] = []

            # calculate edge weight
            travel_time = float(connections["Travel Time"])
            travel_delay = float(connections["Traffic Delay"])
            total_travelCost = travel_delay + travel_time

            # build the edge connection
            network[start_station].append(
                {"Start": start_station, "End": destination_station,
                 "Distance": total_travelCost})

        return network

    def build_priority_table(self, call_table):

        # call priority table
        priority_call = {}

        call_file = self.load_data(call_table)

        for priority_calls in call_file:
            # init dict key values {key, value}
            call_type = priority_calls["Call Type"]
            call_priority = int(priority_calls["Priority"])

            priority_call[call_type] = call_priority

        return priority_call

    # ---------------------------------------------------------
    # FUNCTION: Dijkstra's algorithm
    # ---------------------------------------------------------
    def dijkstra(self, target_graph, initial_location):

        # Distances from start is 0
        # ------------------------------
        distances = {initial_location: 0}
        # ------------------------------

        # Distances from start location to every other station is infinity
        # ------------------------------
        for station in target_graph:
            if station == initial_location:
                continue

            distances[station] = math.inf

        # store locations in a visited set
        visited = set()

        # init priority queue
        priority_queue = []

        # push onto priority_queue
        heapq.heappush(priority_queue, (0, initial_location))

        while priority_queue:
            current_distance, current_location = heapq.heappop(priority_queue)

            # skip locations already taken
            if current_location in visited:
                continue

            visited.add(current_location)

            for edge in target_graph[current_location]:
                neighbor = edge["Destination Station"]
                weight = edge["weight"]

                new_distance = current_distance + weight

                if new_distance < distances[neighbor]:
                    distances[neighbor] = new_distance
                    heapq.heappush(priority_queue, (new_distance, neighbor))

            return distances

    def bellman_ford(self, route_graph, initial_vertex):

        # distances at starting vertex is assumed 0
        distances = {initial_vertex: 0}

        # all other distances are set to infinity
        for vertices in route_graph:
            if vertices == initial_vertex:
                continue
            distances[vertices] = math.inf

        # Let n be the number of vertices in the graph
        # Loop through n - 1 times
        n = len(route_graph)
        for i in range(n - 1):
            updated = False
            for u in route_graph:
                for edge in route_graph[u]:
                    v = edge["End"]
                    weight = edge["Distance"]
                    current_distance = distances[u] + weight
                    if current_distance < distances[v]:
                        distances[v] = current_distance
                        updated = True

            if not updated:
                break

        # check again for negative weight cycle
        # if found return ---- endless cycle
        for u in route_graph:
            for edge in route_graph[u]:
                v = edge["Start"]
                weight = edge["Distance"]
                current_distance = distances[u] + weight
                if current_distance < distances[v]:
                    return -1

        return distances

    def execute_dispatch(self, route_graph, call_file, call_priority, ambulance_data):
        dispatch_results = []
        total_time_elapsed = 0
        calls = self.load_data(call_file)
        ambulance_data = self.load_data(ambulance_data)
        for i in range(10):
            # -----------------
            # Two empty containers,
            # one will hold dispatch decisions
            # and one will store the distances in each route
            ambulance_routes = {}
            # -----------------

            # process priority calls  and build the priority table
            call_priority_table = self.build_priority_table(call_priority)
            # ----------------------

            for call in calls:
                call_type = call["Call Type"]
                priority = call_priority_table[call_type]
                call["Priority"] = priority

            # sort calls by priority so much urgent ones come from
            calls.sort(key=lambda c: c["Priority"])

            # clock start time
            run_time_start = time.perf_counter()

            # -----------------------------
            # For each ambulance in ambulance,
            # grab each ambulance number and grab it's staging location,
            # build the network graph and calculate each shortest distance from
            # every location from the ambulances staging location, and
            # store that information in a dictionary ambulance routes
            route = self.build_graph(route_graph)
            for ambulances in ambulance_data:
                ambulance_number = ambulances["Ambulance Number"]
                staging_location = ambulances["Staging Location"]
                # result holds the shortest distances
                result = self.bellman_ford(route, staging_location)

                # Dict: (Key is ambulance number and keys are route distances)
                ambulance_routes[ambulance_number] = result
            # ---------------------------------------------

            # check every call for an ambulance closest to the call
            for call in calls:
                call_location = call["Location"]
                best_ambulance = None
                shortest_distance = float(math.inf)
                for ambulance, distances in ambulance_routes.items():

                    # compare distances and,
                    # update the shortest distance to that location
                    # with the best ambulance
                    if distances[call_location] < shortest_distance:
                        shortest_distance = distances[call_location]
                        best_ambulance = ambulance

                # calculate total run_time,
                # and append the data to the dictionary dict
                run_time_end = time.perf_counter()
                total_time_elapsed += run_time_end - run_time_start
                dispatch_results.append(
                    {"Call Type": call["Call Type"],
                     "Call_ID": call.get("Call ID"), "Call Location": call_location,
                     "Selected_Ambulance": best_ambulance,
                     "Shortest_distance": shortest_distance,
                     "Total Time": total_time_elapsed})
            print(f"\nRun {i}")
            self.summary_table(dispatch_results)
        print(f"\nAverage exceuction time: {total_time_elapsed / len(dispatch_results):.6f} seconds")
        return dispatch_results

    def summary_table(self, dispatch_results):

        if isinstance(dispatch_results, list):

            if not dispatch_results:
                print(" No results to display ")
                return

            # grabs column headers from dispatch results
            headers = list(dispatch_results[0].keys())
            col_widths = {h: len(h) for h in headers}

            # Expand each column's width to fit its widest value
            for record in dispatch_results:
                for h in headers:
                    value_length = len(str(record[h]))
                    if value_length > col_widths[h]:
                        col_widths[h] = value_length

            # Build and print the header row
            header_row = "  ".join(h.ljust(col_widths[h]) for h in headers)
            print(header_row)
            print("-" * len(header_row))

            # Print each data row, padded to match
            for record in dispatch_results:
                row = "  ".join(str(record[h]).ljust(col_widths[h]) for h in headers)
                print(row)

        else:

            headers = ["Call Type", "Priority_Number"]
            col_widths = {h: len(h) for h in headers}

            for key, value in dispatch_results.items():
                for h in headers:

                    if len(str(key)) > col_widths["Call Type"]:
                        col_widths["Call Type"] = len(str(key))

                    if len(str(value)) > col_widths["Call Type"]:
                        col_widths["Priority_Number"] = len(str(value))

            header_row = "  ".join(h.ljust(col_widths[h]) for h in headers)
            print(header_row)
            print("-" * len(header_row))

            for key, value in dispatch_results.items():
                row = "  ".join(
                    [str(key).ljust(col_widths["Call Type"]), str(value).ljust(col_widths["Priority_Number"])])
                print(row)

    def summary_graph(self, route_graph):

        headers = ["Start", "End", "Distance"]
        col_widths = {h: len(h) for h in headers}

        for key, value in route_graph.items():
            for edge in value:

                if len(str(edge["Start"])) > col_widths["Start"]:
                    col_widths["Start"] = len(str(edge["Start"]))

                if len(str(edge["End"])) > col_widths["End"]:
                    col_widths["End"] = len(str(edge["End"]))

                if len(str(edge["Distance"])) > col_widths["Distance"]:
                    col_widths["Distance"] = len(str(edge["Distance"]))

        # Build the header row
        header_row = "  ".join(h.ljust(col_widths[h]) for h in headers)
        print(header_row)
        print("-" * len(header_row))

        #
        for key, value in route_graph.items():
            for edge in value:
                row = "  ".join(
                    [str(edge["Start"]).ljust(col_widths["Start"]), str(edge["End"]).ljust(col_widths["End"]),
                     str(edge["Distance"]).ljust(col_widths["Distance"])])
                print(row)
